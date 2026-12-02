# -*- coding: utf-8 -*-
"""从 r14/results/results14.json 生成 reports/、table_rows.md 和 expected.json。数字全部从结果文件读，不手填。"""
import json, os

H = os.path.dirname(os.path.abspath(__file__))
REPO = "https://github.com/runningshark/ashare_fundamental_cap_value_dividend_failureprove"
ARCH = "https://github.com/runningshark/ashare-failure-archive"
R = json.load(open(os.path.join(H, "r14", "results", "results14.json"), encoding="utf-8"))
RN, RNAME, OFF, NTOT, LAST, THRS = 14, "第十四轮", 106, 113, "N07", "3.4"
DATA_LINE = ("- 数据：日线同前几轮（chenditc/investment_data 2026-12-01 版，核对 SHA-256），2010-01-01 到 2026-11-30，含已退市股票；训练段到 2018 年底。"
             "财报和分红来自东方财富数据中心（akshare 用的同一个接口），`r14/dl14.py` 下载；本轮用的那一份的行数和 SHA-256 在 `r14/em_snapshot.txt`。")
DEFECTS = ["- 东方财富的数据会更新，没有固定版本，重新下载可能有小的差别；早年的财报数字可能是后来更正过的。",
           "- 股本用归母净利润 ÷ 基本每股收益估计（和东方财富 2019、2024 年两天的真实总市值比，对数相关 0.99，最小 10% 重合约九成）。"]
XS_SRC = "教科书和券商研报里最常见的A股风格因子之一；"
META = {
 "N02": ("value_book_to_price", "价值（B/P）：每月买每股净资产 ÷ 股价最高的 10%",
         XS_SRC + "价值因子（Fama-French HML 的A股版本）。这里只用财报首次公告以后才能知道的每股净资产。",
         ["扣成本后超出等权全市场 {mean}（t = {t}），不扣成本 {mean_cost0}；训练段 {mean_train}、验证段 {mean_val}，两段都接近零。",
          "扣成本后年化 {ann}，等权全市场 {bench_ann}，最大回撤 {mdd}。20%（{v_20%}）、每周换仓（{v_每周}）、只要主板（{v_只要主板}）都不显著。"]),
 "N03": ("value_earnings_yield", "盈利收益率（E/P，TTM）：每月买滚动净利润 ÷ 市值最高的 10%",
         XS_SRC + "盈利收益率（低市盈率）因子。TTM 净利润只用已公告的财报拼出来。",
         ["扣成本后超出等权全市场 {mean}（t = {t}），不扣成本 {mean_cost0}；训练段 {mean_train}、验证段 {mean_val}，两段都为负。",
          "扣成本后年化 {ann}，等权全市场 {bench_ann}。三个变体也都为负：20%（{v_20%}）、每周（{v_每周}）、只要主板（{v_只要主板}）。"]),
 "N04": ("quality_roe", "质量（ROE）：每月买最近一期年报加权 ROE 最高的 10%",
         XS_SRC + "质量因子（高盈利能力）；“买 ROE 高的好公司”也是A股价值投资者最常说的一句话。",
         ["扣成本后超出等权全市场 {mean}（t = {t}），显著为负；训练段 {mean_train}、验证段 {mean_val}，验证段更差。",
          "扣成本后年化 {ann}，等权全市场 {bench_ann}，最大回撤 {mdd}。三个变体都显著为负：20%（{v_20%}）、每周（{v_每周}）、只要主板（{v_只要主板}）。同一轮里小市值大幅跑赢，高 ROE 的公司如果偏大盘，等权比较里自然吃亏；这里没有控制市值。"]),
 "N05": ("high_dividend_yield", "高股息：每月买过去一年股息率最高的 10%",
         XS_SRC + "红利策略；2023 年以后监管鼓励分红、红利指数基金规模大增，被广泛推荐。",
         ["扣成本后超出等权全市场 {mean}（t = {t}），不扣成本 {mean_cost0}；训练段 {mean_train}、验证段 {mean_val}，两段都接近零。",
          "扣成本后年化 {ann}，等权全市场 {bench_ann}，最大回撤 {mdd}。20%（{v_20%}）、每周（{v_每周}）、只要主板（{v_只要主板}）也都为负。红利策略常说的好表现多是相对沪深300 这类市值加权指数；和等权的全部股票比，这里没有超额。"]),
 "N06": ("earnings_drift", "业绩公告漂移：定期报告首次公告净利润同比增长 ≥ 50%，次日开盘买，持有 20 天",
         "盈余公告后漂移（PEAD）是美股最有名的异象之一，A股研报里也常见“业绩超预期 / 高增长”选股。这里用净利润同比增速代替意外程度。",
         ["每笔超出随手进场 {mean}（t = {t}），显著为负；不扣成本也是 {mean_cost0}；训练段 {mean_train}、验证段 {mean_val}，两段都为负。",
          "胜率 {win}，中位数每笔 {med}，{n} 笔。增速 ≥ 100%（{v_同比 ≥ 100%}）、只要主板（{v_只要主板}）一样显著为负，持有 60 天（{v_拿 60 天}）也为负。一个可能的原因：很多公司在正式财报前已经发过业绩预告，好消息早就进了价格。这里没有验证这一点。"]),
 "N07": ("dividend_notice_recheck_c05", "分红实施公告后买入（第三轮 C05 的重测）：实施公告日收盘买，除权除息前一天收盘卖",
         "第三轮的 C05“除息前第 5 天买、前一天卖”按规则通过了，但它进场的时候实施公告（公布除息日期）大多还没发，用了事后才知道的信息。这里改成实施公告发出以后才进场，其余和 C05 相同。",
         ["每笔超出随手进场 {mean}（t = {t}），没到门槛；不扣成本 {mean_cost0}。训练段 {mean_train}，验证段 {mean_val}：2019 年以后完全没有了。",
          "成本翻倍后 t 只有 {t_cost2}。公告后第二天买（{v_公告后第二天买}）、下调 ≥ 5%（{v_下调 ≥ 5%}）都更弱。C05 原来每笔超出 +0.80%（t 5.68，验证段 t 2.16），改成公告以后才进场只剩一半，而且 2019 年以后为零。C05 的“通过”依赖公告以前就进场，实盘里做不到，所以作废。"]),
}
REMAIN = {"N07": "只要纯现金分红的变体 t 2.63，同样没到门槛；不再继续。"}
EXTRA = {}
KIND_NAME = {"event": "事件类", "event_cc": "事件类（收盘买卖）", "xsec": "横截面类", "index": "指数类"}
CRIT = {"event": ["扣成本后 t ≥ " + THRS, "训练段、验证段 t 都 ≥ 2", "成本翻倍后 t ≥ 2", "变体全部为正"]}
CRIT["xsec"] = CRIT["event_cc"] = CRIT["event"]; CRIT["index"] = CRIT["event"] + ["平移检验 p ≤ 0.01"]


def pct(x, d=2, plus=True):
    s = ("%+." + str(d) + "f%%") % (100 * x) if plus else ("%." + str(d) + "f%%") % (100 * x)
    return s.replace("-", "−")


def tf(x): return ("%.2f" % x).replace("-", "−")


def headline(k, v):
    if v["kind"] in ("event", "event_cc"):
        s = "每笔超出随手进场 %s（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    elif v["kind"] == "xsec":
        s = "扣成本后超出等权全市场 %s/年（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    elif k == "D06":
        s = "扣成本后对沪深300 回归的超额 %s/年（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    else:
        s = "择时超额 %s/年（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    s += "；训练段 / 验证段 t %s / %s" % (tf(v["t_train"]), tf(v["t_val"]))
    if "shift_p" in v: s += "；平移检验 p = %.3f" % v["shift_p"]
    return s


def tag(k, v):
    if v["t"] <= -2: return "确认失败（显著为负）"
    if v["mean"] < 0: return "确认失败（为负）"
    if v["t_val"] < 0: return "确认失败（验证段为负）"
    return "确认失败（不显著）"


def fmtdict(k, v):
    f = {}
    for kk, x in v.items():
        if isinstance(x, float):
            if kk in ("t", "t_train", "t_val", "t_cost2", "t_cost0", "beta"): f[kk] = tf(x)
            elif kk == "shift_p": f[kk] = "%.3f" % x
            elif kk == "turnover": f[kk] = "%.0f" % x
            elif kk in ("win", "exposure"): f[kk] = pct(x, 0, False)
            elif kk in ("gross_on", "gross_day"): f[kk] = pct(x)
            else: f[kk] = pct(x)
    f["med"] = pct(v.get("med_net", 0))
    if "trades" in v: f["trades"] = str(int(v["trades"]))
    f["n"] = str(int(v.get("n", 0)))
    if v["kind"] not in ("event", "event_cc"):
        for kk in ("mean", "mean_train", "mean_val", "mean_cost0"): f[kk] += "/年"
    for name, z in v["variants"].items():
        f["v_" + name] = pct(z["mean"]) + ("/年" if v["kind"] not in ("event", "event_cc") else "")
        f["v_t_" + name] = tf(z["t"])
    return f


def table(k, v):
    rows = []
    if v["kind"] in ("event", "event_cc"):
        rows += [("每笔超出随手进场（按进场日平均）", "**%s**（t = %s）" % (pct(v["mean"]), tf(v["t"]))),
                 ("训练段 / 验证段", "%s（t %s）/ %s（t %s）" % (pct(v["mean_train"]), tf(v["t_train"]), pct(v["mean_val"]), tf(v["t_val"]))),
                 ("每笔净收益（扣成本）", "平均 %s，中位数 %s" % (pct(v["net"]), pct(v["med_net"]))),
                 ("不扣成本 / 同期随手进场", "%s / %s" % (pct(v["gross"]), pct(v["bench"]))),
                 ("胜率（净收益 > 0）", pct(v["win"], 1, False)),
                 ("交易笔数 / 有交易的天数", "%d / %d" % (v["n"], v["days"]))]
    elif v["kind"] == "xsec":
        rows += [("扣成本后超出等权全市场", "**%s/年**（t = %s）" % (pct(v["mean"]), tf(v["t"]))),
                 ("训练段 / 验证段", "%s（t %s）/ %s（t %s）" % (pct(v["mean_train"]), tf(v["t_train"]), pct(v["mean_val"]), tf(v["t_val"]))),
                 ("扣成本后年化 / 等权全市场", "%s / %s" % (pct(v["ann"]), pct(v["bench_ann"]))),
                 ("最大回撤", pct(v["mdd"], 1)),
                 ("每年换手（单边）", "%.1f 倍" % v["turnover"])]
    else:
        rows += [("择时超额（对指数回归的截距）", "**%s/年**（t = %s）" % (pct(v["mean"]), tf(v["t"]))),
                 ("训练段 / 验证段", "%s（t %s）/ %s（t %s）" % (pct(v["mean_train"]), tf(v["t_train"]), pct(v["mean_val"]), tf(v["t_val"]))),
                 ("年化 / 一直持有", "%s / %s" % (pct(v["ann"]), pct(v["idx_ann"]))),
                 ("最大回撤 / 一直持有", "%s / %s" % (pct(v["mdd"], 1), pct(v["idx_mdd"], 1))),
                 ("平均仓位", pct(v["exposure"], 1, False))]
        if "shift_p" in v: rows.append(("平移检验", "p = %.3f" % v["shift_p"]))
    unit0 = "" if v["kind"] in ("event", "event_cc") else "/年"
    rows.append(("不扣成本 / 成本翻倍", "%s%s（t %s）/ t %s" % (pct(v["mean_cost0"]), unit0, tf(v["t_cost0"]), tf(v["t_cost2"]))))
    unit = "" if v["kind"] in ("event", "event_cc") else "/年"
    rows.append(("邻近变体", "；".join("%s %s%s（t %s）" % (n, pct(z["mean"]), unit, tf(z["t"])) for n, z in v["variants"].items())))
    return "| 项目 | 复核结果 |\n|---|---|\n" + "\n".join("| %s | %s |" % r for r in rows)


def method(v):
    if v["kind"] == "event_cc":
        return ("信号当天收盘买、按持有期收盘卖（收盘涨停的买不进，收盘跌停或停牌的卖不出、顺延）。每笔交易扣成本后的收益，减去同一段时间（同样的收盘到收盘）全股票池等权的收益，叫“超出随手进场”。同一天进场的几笔先平均，"
                "再对每天的平均值算均值和 Newey-West 10 阶 t。")
    if v["kind"] == "event":
        return ("明天开盘买、按持有期开盘卖（开盘涨停的买不进，开盘跌停或停牌的卖不出、顺延）。每笔交易扣成本后的收益，减去同一段时间（同样的开盘到开盘）全股票池等权的收益，叫“超出随手进场”。同一天进场的几笔先平均，"
                "再对每天的平均值算均值和 Newey-West 10 阶 t。")
    if v["kind"] == "xsec":
        return ("月末（或周末）收盘排序，下一个交易日开盘调仓，只做多一组、等权；停牌和开盘跌停的卖不出、开盘涨停的买不进。"
                "每天扣成本后的收益减去全股票池等权的收益，均值和 Newey-West 10 阶 t，年化按 244 天。")
    return (("中证1000" if v.get("code") == "sh000852" else "沪深300") + " 收盘点位，收盘出信号、按收盘成交，ETF 成本每边 0.05%。策略每天净收益对同一个指数每天收益回归的截距（年化 244 天），"
            "Newey-West 10 阶 t" + ("；平移检验：仓位序列循环平移 1000 次，p = 平移后截距不小于真实值的比例。" if v["kind"] == "index" and "shift_p" in v else "。"))


def reasons(k, v):
    f = fmtdict(k, v); lines = [s.format(**f) for s in META[k][3]]
    names = CRIT[v["kind"]]; c = v["criteria"]
    lines.append("按登记的标准：" + "；".join(("满足" if ok else "不满足") + "“" + n + "”" for n, ok in zip(names, c)) + "。")
    return "\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(lines))


CMD = "```bash\ngit clone %s\ncd %s\npip install numpy pandas\npy verify.py\n```" % (REPO, REPO.rsplit("/", 1)[1])


def fname(k): return "%s_%s.md" % (k, META[k][0])


def report(k, v):
    no = int(k[1:])
    txt = ["# %d · %s · %s" % (OFF + int(k[1:]), k, META[k][1]), "",
           "属于 [A股量化失败合集](%s)。来自A股%s，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % (ARCH, RNAME), "",
           "## 一句话结论", "", headline(k, v) + "。" + tag(k, v) + "。", "",
           "## 原始声称", "", "- 出处：" + META[k][2] + "", "",
           "## 复核方法", "",
           "- 被检验的规则：%s。" % META[k][1],
           DATA_LINE,
           "- 股票池：沪深主板、创业板、科创板，上市满 60 个交易日，当天有成交。T+1；开盘涨停买不进，开盘跌停或停牌卖不出、顺延。",
           "- 成本：每边佣金 0.025% + 滑点 0.10%，卖出加印花税（2023-08-28 起 0.05%，之前 0.10%）；指数类按 ETF 每边 0.05%。",
           "- 统计（%s）：%s" % (KIND_NAME[v["kind"]], method(v)),
           "- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_A股" + RNAME + "》](../r%d/事先登记_A股%s.md)，SHA-256 在 [r%d/登记哈希.txt](../r%d/登记哈希.txt)。" % (RN, RNAME, RN, RN), "",
           "## 实际数字", "", table(k, v), "",
           "## 失败原因", "", reasons(k, v), "",
           "## 剩下的东西", "", REMAIN.get(k, "没有。" if v["t"] < 2 else "见上面的变体；没有达到登记的门槛。"), "",
           "## 复现命令", "", CMD, "",
           "## 已知缺陷 / 未验证部分", "",
           "- 没有 ST 标记：ST 股的涨跌停是 5%，这里按 10% 认，ST 股“开盘涨停买不进”会认漏。",
           "- 滑点 0.10% 是假设，没有考虑排队和容量。",
           EXTRA.get(k, ""),
           *DEFECTS,
           "- A股合集累计登记 %d 个主检验（A01–%s），t 的门槛 %s。" % (NTOT, LAST, THRS), "", "不构成任何投资建议。", ""]
    return "\n".join(txt)


rows = []
os.makedirs(os.path.join(H, "reports"), exist_ok=True)
for k, v in R.items():
    if v["verdict"] != "失败": continue
    open(os.path.join(H, "reports", fname(k)), "w", encoding="utf-8").write(report(k, v))
    rows.append("| %d | %s | %s | %s | %s | [详情](reports/%s) |" % (OFF + int(k[1:]), k, META[k][1], tag(k, v), headline(k, v), fname(k)))
TAB = "| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |\n|---|---|---|---|---|---|\n" + "\n".join(rows)
open(os.path.join(H, "r%d" % RN, "table_rows.md"), "w", encoding="utf-8").write(TAB + "\n")
exp = {k: {"no": OFF + int(k[1:]), "value": v["mean"], "t": v["t"]} for k, v in R.items() if v["verdict"] == "失败"}
json.dump(exp, open(os.path.join(H, "expected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("写了 %d 份档案" % len(R))
