# -*- coding: utf-8 -*-
"""A股第十四轮：市值、价值、质量、股息、业绩公告漂移、分红实施公告（C05 重测）。
先 py dl14.py 下载数据，再 py r14.py（写 results/results14.json）。规则见《事先登记_A股第十四轮.md》。
成本、涨跌停、统计量沿用第一轮（engine1）。"""
import json, os, gzip, gc
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, N, VALID, UNIV, CLOSE, LASTV, STAMP, T0, ev_stats, xsec, xs_stats, _exit, CUM_OO
from common import H, COMM, SLIP

E1.THR = 3.4
CODES = list(P["codes"]); CIDX = {c: i for i, c in enumerate(CODES)}
EM = os.path.join(H, "data", "em")
np.seterr(invalid="ignore", divide="ignore")
RAW = pd.DataFrame(P["raw_close"]).ffill().values
ADJ = CLOSE
REF = P["ref"]
CUM_CC = np.concatenate([[0.0], np.cumsum(np.log1p(E1.BENCH_CC))])
for _k in ("raw_open", "raw_high", "raw_low", "up", "dn", "touch_up", "high", "low"):
    P.pop(_k, None)
for _k in ("R_CO", "R_CC"):
    setattr(E1, _k, None)
gc.collect()
MAIN = np.array([c.startswith("sh60") or c.startswith("sz00") for c in CODES])
MAINM = np.broadcast_to(MAIN, (T, N))


def code_of(s):
    s = str(s)
    return ("sh" if s.startswith("6") else "sz") + s


def rows(name):
    with gzip.open(os.path.join(EM, name), "rt", encoding="utf-8") as f:
        for l in f:
            yield json.loads(l)


def tidx(day):
    """某个日期（含）之后第一个交易日的位置；超出区间返回 None。"""
    k = int(np.searchsorted(D, pd.Timestamp(day[:10])))
    return k if k < T else None


def ffill_set(events):
    """events: [(t, j, v)]，同一格子取最后写入的；向下沿用。"""
    a = np.full((T, N), np.nan, np.float32)
    for t, j, v in events:
        a[t, j] = v
    return pd.DataFrame(a).ffill().values.astype(np.float32)


# ---------------------------------------------------------------- 财报
def fundamentals():
    by = {}
    for r in rows("fin.jsonl.gz"):
        c = code_of(r["SECURITY_CODE"])
        if c not in CIDX or not r["NOTICE_DATE"] or not r["REPORTDATE"]: continue
        by.setdefault(CIDX[c], []).append(r)
    ev_mcapK, ev_bpK, ev_np, ev_roe, ev_pead = [], [], [], [], []
    for j, rs in by.items():
        rs.sort(key=lambda r: (r["NOTICE_DATE"], r["REPORTDATE"]))
        cum = {}                       # 报告期 -> 累计归母净利润（只记已公告的）
        latest = ""                    # 已公告的最新报告期
        for r in rs:
            a = tidx(r["NOTICE_DATE"])
            if a is None: continue
            rd = r["REPORTDATE"][:10]
            npv = r["PARENT_NETPROFIT"]
            if npv is not None: cum[rd] = npv
            if rd < latest: continue  # 更早报告期的补发，不覆盖最新
            latest = rd
            px, ad = RAW[a, j], ADJ[a, j]
            if not (np.isfinite(px) and np.isfinite(ad) and px > 0): continue
            eps = r["BASIC_EPS"]
            if npv is not None and eps is not None and abs(eps) >= 0.005 and npv * eps > 0:
                ev_mcapK.append((a, j, (npv / eps) * px / ad))
            if r["BPS"] is not None:
                ev_bpK.append((a, j, r["BPS"] * ad / px))
            # TTM 净利润
            y, md = int(rd[:4]), rd[5:]
            if md == "12-31":
                ttm = npv
            else:
                ann, prev = cum.get("%d-12-31" % (y - 1)), cum.get("%d-%s" % (y - 1, md))
                ttm = npv + ann - prev if None not in (npv, ann, prev) else None
            ev_np.append((a, j, np.inf if ttm is None else ttm))   # inf = 这一期算不出，不沿用旧值
            if md == "12-31" and r["WEIGHTAVG_ROE"] is not None:
                ev_roe.append((a, j, r["WEIGHTAVG_ROE"]))
            g = r["SJLTZ"]
            if npv is not None and npv > 0 and g is not None:
                ev_pead.append((a, j, g))
    mcap = ffill_set(ev_mcapK) * ADJ
    bp = ffill_set(ev_bpK) / ADJ
    npttm = ffill_set(ev_np); npttm[~np.isfinite(npttm)] = np.nan
    ep = np.where(mcap > 0, npttm / mcap, np.nan)
    roe = ffill_set(ev_roe)
    return mcap.astype(np.float32), bp.astype(np.float32), ep.astype(np.float32), roe, ev_pead


def div_yield():
    add = np.zeros((T + 1, N))
    for r in rows("bonus.jsonl.gz"):
        c = code_of(r["SECURITY_CODE"]); cash = r["PRETAX_BONUS_RMB"]
        if c not in CIDX or not cash or not r["EX_DIVIDEND_DATE"]: continue
        j = CIDX[c]; e = tidx(r["EX_DIVIDEND_DATE"])
        if e is None or D[e] != pd.Timestamp(r["EX_DIVIDEND_DATE"][:10]): continue
        f = ADJ[e, j] / RAW[e, j]
        if not np.isfinite(f): continue
        v = cash / 10 * f
        k = int(np.searchsorted(D, D[e] + pd.Timedelta(days=365)))
        add[e, j] += v; add[min(k, T), j] -= v
    s = np.cumsum(add[:T], axis=0)
    y = np.where(s > 1e-9, s / ADJ, np.nan)
    return y.astype(np.float32)


# ---------------------------------------------------------------- 事件
def trades_fixed_noov(entry, hold, cost=1.0):
    """t 收盘出信号，t+1 开盘买，持有 hold 天开盘卖；同一只股票持仓期间不重复进场。"""
    entry = entry & UNIV
    out = []
    for j in range(N):
        ts = np.where(entry[:, j])[0]; free = 0; i = 0
        while i < len(ts):
            t = ts[i]
            if t < free: i = np.searchsorted(ts, free); continue
            e = t + 1
            if e >= T - 1 or not VALID[e, j] or P["open_up"][e, j]: i += 1; continue
            x, px = _exit(j, e + hold)
            if x is None: break
            g = px / P["open"][e, j] - 1
            net = (1 + g) * (1 - cost * (COMM + SLIP + STAMP[x])) / (1 + cost * (COMM + SLIP)) - 1
            out.append((e, j, x, g, net, np.expm1(CUM_OO[x] - CUM_OO[e])))
            free = x; i = np.searchsorted(ts, free)
    return np.array(out) if out else np.zeros((0, 6))


def trades_cc(ev, cost=1.0):
    """同第三轮：t 收盘买（收盘涨停买不进），计划 x0 收盘卖（收盘跌停或停牌顺延）。"""
    out = []
    for t, j, x0 in ev:
        if t < T0 - 30 or t >= T - 1 or x0 <= t: continue
        if not UNIV[t, j] or not VALID[t, j] or P["close_up"][t, j]: continue
        x = None
        for k in range(21):
            y = x0 + k
            if y >= T: break
            if y > LASTV[j]: x, px = y, CLOSE[LASTV[j], j]; break
            if VALID[y, j] and not P["close_dn"][y, j]: x, px = y, P["close"][y, j]; break
        else:
            x, px = y, CLOSE[y, j]
        if x is None: continue
        g = px / P["close"][t, j] - 1
        net = (1 + g) * (1 - cost * (COMM + SLIP + STAMP[x])) / (1 + cost * (COMM + SLIP)) - 1
        out.append((t, j, x, g, net, np.expm1(CUM_CC[x] - CUM_CC[t])))
    return np.array(out) if out else np.zeros((0, 6))


def bonus_events():
    """分红实施：(实施公告日位置, j, 除权日位置, 价格下调幅度, 是否纯现金)。"""
    rprev = np.vstack([np.full(N, np.nan), RAW[:-1]])
    out = []
    for r in rows("bonus.jsonl.gz"):
        c = code_of(r["SECURITY_CODE"])
        if c not in CIDX or not r["EX_DIVIDEND_DATE"] or not r["NOTICE_DATE"]: continue
        j = CIDX[c]; e = tidx(r["EX_DIVIDEND_DATE"])
        if e is None or D[e] != pd.Timestamp(r["EX_DIVIDEND_DATE"][:10]) or not VALID[e, j]: continue
        n = tidx(r["NOTICE_DATE"])
        if n is None: continue
        y = 1 - REF[e, j] / rprev[e, j]
        if not np.isfinite(y): continue
        cash_only = not (r.get("BONUS_IT_RATIO") or 0) > 0
        out.append((n, j, e, float(y), cash_only))
    return out


NAMES = {"N01": "小市值", "N02": "价值（B/P）", "N03": "盈利收益率（E/P）", "N04": "质量（ROE）", "N05": "高股息",
         "N06": "业绩公告漂移", "N07": "分红实施公告后买入（C05 重测）"}


def main():
    R = {}

    def xs(key, score, low, variants_extra=True):
        mk = lambda c, q=0.1, f="M", ex=None: xsec(score, q, f, low, extra=ex, cost=c)
        st = xs_stats(*mk(1.0)); st["t_cost2"] = xs_stats(*mk(2.0))["t"]; z = xs_stats(*mk(0.0)); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        V = {"20%": lambda: mk(1.0, q=0.2), "每周": lambda: mk(1.0, f="W"), "只要主板": lambda: mk(1.0, ex=MAINM)}
        st["variants"] = {k: {kk: xs_stats(*f())[kk] for kk in ("mean", "t")} for k, f in V.items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], False); st["kind"] = "xsec"; st["name"] = NAMES[key]; R[key] = st
        print(key, NAMES[key], st["verdict"], "超额 %+.2f%%/年 t %.2f 训练 %.2f 验证 %.2f" % (100 * st["mean"], st["t"], st["t_train"], st["t_val"]),
              {k: round(v["t"], 2) for k, v in st["variants"].items()}, flush=True)

    mcap, bp, ep, roe, pead = fundamentals(); gc.collect()
    cov = lambda a: float(np.mean(np.isfinite(a[T0:])[UNIV[T0:]]))
    print("覆盖率 市值 %.3f B/P %.3f E/P %.3f ROE %.3f" % (cov(mcap), cov(bp), cov(ep), cov(roe)), flush=True)
    xs("N01", mcap, True)
    xs("N02", np.where(bp > 0, bp, np.nan).astype(np.float32), False); del bp
    xs("N03", np.where(ep > 0, ep, np.nan).astype(np.float32), False); del ep
    xs("N04", roe, False); del roe, mcap; gc.collect()
    dy = div_yield(); print("股息率覆盖率 %.3f" % cov(dy), flush=True)
    xs("N05", dy, False); del dy; gc.collect()

    def ev(key, mk, variants, kind="event"):
        st = ev_stats(mk(1.0)); st["t_cost2"] = ev_stats(mk(2.0))["t"]; z = ev_stats(mk(0.0)); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: ev_stats(f())[kk] for kk in ("mean", "t", "n")} for k, f in variants.items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], False); st["kind"] = kind; st["name"] = NAMES[key]; R[key] = st
        print(key, NAMES[key], st["verdict"], "超额 %+.3f%% t %.2f 训练 %.2f 验证 %.2f n %d" % (100 * st["mean"], st["t"], st["t_train"], st["t_val"], st["n"]),
              {k: (round(v["t"], 2), v["n"]) for k, v in st["variants"].items()}, flush=True)

    def sig(th, main=False):
        m = np.zeros((T, N), bool)
        for a, j, g in pead:
            if g >= th: m[a, j] = True
        return m & MAINM if main else m
    s50, s100 = sig(50), sig(100)
    ev("N06", lambda c: trades_fixed_noov(s50, 20, c),
       {"拿 60 天": lambda: trades_fixed_noov(s50, 60), "同比 ≥ 100%": lambda: trades_fixed_noov(s100, 20),
        "只要主板": lambda: trades_fixed_noov(sig(50, True), 20)})
    del s50, s100; gc.collect()

    B = bonus_events()
    def bev(lo, lag=0, cash=False):
        return [(n + lag, j, e - 1) for n, j, e, y, co in B if lo <= y < 0.20 and n + lag <= e - 2 and (co or not cash)]
    print("N07 事件数", len(bev(0.03)), "（实施公告太晚而放弃的", sum(1 for n, j, e, y, co in B if 0.03 <= y < 0.2 and n > e - 2), "）", flush=True)
    ev("N07", lambda c: trades_cc(bev(0.03), c),
       {"公告后第二天买": lambda: trades_cc(bev(0.03, 1)), "下调 ≥ 5%": lambda: trades_cc(bev(0.05)),
        "只要纯现金": lambda: trades_cc(bev(0.03, cash=True))}, kind="event_cc")

    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results14.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
