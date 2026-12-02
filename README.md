# ashare_fundamental_cap_value_dividend_failureprove

**价值（B/P、E/P）、质量（ROE）、高股息、业绩公告漂移、分红实施公告后买入（第三轮 C05 的重测）：A股第十四轮，6 条失败。** 属于 [A股量化失败合集 ashare-failure-archive](https://github.com/runningshark/ashare-failure-archive)。

同一轮的 N01（小市值）按登记的标准不是失败，按合集的规矩不公开。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 108 | N02 | 价值（B/P）：每月买每股净资产 ÷ 股价最高的 10% | 确认失败（为负） | 扣成本后超出等权全市场 −0.15%/年（t = −0.04）；训练段 / 验证段 t −0.17 / 0.16 | [详情](reports/N02_value_book_to_price.md) |
| 109 | N03 | 盈利收益率（E/P，TTM）：每月买滚动净利润 ÷ 市值最高的 10% | 确认失败（为负） | 扣成本后超出等权全市场 −3.19%/年（t = −0.83）；训练段 / 验证段 t −0.54 / −0.65 | [详情](reports/N03_value_earnings_yield.md) |
| 110 | N04 | 质量（ROE）：每月买最近一期年报加权 ROE 最高的 10% | 确认失败（显著为负） | 扣成本后超出等权全市场 −5.60%/年（t = −2.35）；训练段 / 验证段 t −1.25 / −2.25 | [详情](reports/N04_quality_roe.md) |
| 111 | N05 | 高股息：每月买过去一年股息率最高的 10% | 确认失败（为负） | 扣成本后超出等权全市场 −0.60%/年（t = −0.19）；训练段 / 验证段 t −0.21 / −0.04 | [详情](reports/N05_high_dividend_yield.md) |
| 112 | N06 | 业绩公告漂移：定期报告首次公告净利润同比增长 ≥ 50%，次日开盘买，持有 20 天 | 确认失败（显著为负） | 每笔超出随手进场 −0.65%（t = −3.32）；训练段 / 验证段 t −2.72 / −1.98 | [详情](reports/N06_earnings_drift.md) |
| 113 | N07 | 分红实施公告后买入（第三轮 C05 的重测）：实施公告日收盘买，除权除息前一天收盘卖 | 确认失败（验证段为负） | 每笔超出随手进场 +0.38%（t = 2.75）；训练段 / 验证段 t 3.67 / −0.05 | [详情](reports/N07_dividend_notice_recheck_c05.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；登记和代码在 `r14/`（引擎沿用前几轮）
- 日线约 570 MB，不随仓库转发；财报和分红从东方财富数据中心下载（akshare 用的同一个接口）。`py verify.py` 第一次运行时自动下载

```bash
git clone https://github.com/runningshark/ashare_fundamental_cap_value_dividend_failureprove
cd ashare_fundamental_cap_value_dividend_failureprove
pip install numpy pandas
py verify.py
```

不构成任何投资建议。
