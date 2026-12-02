# -*- coding: utf-8 -*-
"""下载第十四轮用的数据：
1. A股日线：chenditc/investment_data 的 qlib 格式数据，固定用 2026-12-01 这一版（约 570 MB，核对 SHA-256），解压到 data/qlib_bin；
2. 东方财富数据中心（akshare 用的同一个接口）：业绩报表、分红送配，存到 data/em。东方财富的数据没有固定版本，
   本轮用的那一份的行数和 SHA-256 记在 em_snapshot.txt，重新下载的可能有小的差别。"""
import hashlib, os, sys, tarfile, urllib.request
from emdl import dl

URL = "https://github.com/chenditc/investment_data/releases/download/2026-12-01/qlib_bin.tar.gz"
SHA = "f75568b476c2d9e12d6d2326ac38c9894cd6d90944a12b2373a771ffa6c686a4"
H = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(H, "data"); EM = os.path.join(D, "em")
os.makedirs(EM, exist_ok=True)
if not os.path.exists(os.path.join(D, "qlib_bin", "calendars", "day.txt")):
    f = os.path.join(D, "qlib_bin.tar.gz")
    if not os.path.exists(f):
        print("下载", URL); urllib.request.urlretrieve(URL, f)
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    if h.hexdigest() != SHA: sys.exit("SHA-256 不一致：%s（应为 %s）" % (h.hexdigest(), SHA))
    with tarfile.open(f) as t: t.extractall(D, filter="data")
J = lambda n: os.path.join(EM, n)
if not os.path.exists(J("fin.jsonl.gz")):
    dl("RPT_LICO_FN_CPD", "SECURITY_CODE,NOTICE_DATE,UPDATE_DATE,REPORTDATE,BASIC_EPS,DEDUCT_BASIC_EPS,PARENT_NETPROFIT,TOTAL_OPERATE_INCOME,"
       "WEIGHTAVG_ROE,YSTZ,SJLTZ,BPS,MGJYXJJE,XSMLL,SECURITY_TYPE", "SECURITY_CODE,REPORTDATE", J("fin.jsonl.gz"), "(REPORTDATE>='2007-01-01')")
if not os.path.exists(J("bonus.jsonl.gz")):
    dl("RPT_SHAREBONUS_DET", "ALL", "EX_DIVIDEND_DATE,SECURITY_CODE", J("bonus.jsonl.gz"), "(EX_DIVIDEND_DATE>='2009-06-01')")
print("数据就绪")
