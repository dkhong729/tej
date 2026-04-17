# Macro Stats Validation (Random Sampling + Source Check)

- Generated at: 2026-04-17 11:37:36
- Data files: `reg-dreamy-dashboard\public\data\dashboard-data.json` | `data\processed\reg_listing_analysis\reg_day_valuation_2007plus.csv` | `data\processed\reg_listing_analysis\pre4q_company_metrics_2007plus.csv`

## Metric Definition Mapping

| Metric | Definition | Source Column |
|---|---|---|
| Avg Close (NTD) | `mean(close)` | `reg_day_valuation_2007plus.csv` column #4 |
| Avg MCap (Million NTD) | `mean(mcap)` | `reg_day_valuation_2007plus.csv` column #5 |
| Median PE | `median(PE)` | `reg_day_valuation_2007plus.csv` column #6 |
| Median PS | `median(PS)` | `reg_day_valuation_2007plus.csv` column #7 |
| Median Revenue (Pre-4Q) | `median(pre4q_revenue_sum)` | `pre4q_company_metrics_2007plus.csv` column `pre4q_revenue_sum` |
| Median Net Income (Pre-4Q) | `median(pre4q_parent_net_income_sum)` | `pre4q_company_metrics_2007plus.csv` column `pre4q_parent_net_income_sum` |

## Full-Population Recompute Check

| Metric | dashboard-data.json | Recomputed from source | Diff | Match (1e-6) |
|---|---:|---:|---:|---|
| Avg Close (NTD) | 86.542439 | 86.542439 | 0.000000 | PASS |
| Avg MCap (Million NTD) | 4574.691537 | 4574.691537 | 0.000000 | PASS |
| Median PE | 25.027200 | 25.027200 | 0.000000 | PASS |
| Median PS | 2.710000 | 2.710000 | 0.000000 | PASS |
| Median Revenue (Pre-4Q) | 1907567.500000 | 1907567.500000 | 0.000000 | PASS |
| Median Net Income (Pre-4Q) | 154574.500000 | 154574.500000 | 0.000000 | PASS |

## Random Company-Level Sample (n=12, seed=20260417)

| Code | Company | close(site) | close(src) | mcap(site) | mcap(src) | pre4q_rev(site) | pre4q_rev(src) | pre4q_net(site) | pre4q_net(src) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3430 | 奇鈦科 | 28.0 | 28.0 | 604.0 | 604.0 | 1962762.0 | 1962762 | 15502.0 | 15502 |
| 3672 | 康聯訊 | 28.6 | 28.6 | 701.0 | 701.0 | 1512698.0 | 1512698 | 109771.0 | 109771 |
| 4728 | 雙美 | 40.0 | 40.0 | 1548.0 | 1548.0 | 102428.0 | 102428 | -66967.0 | -66967 |
| 5222 | 全訊 | 12.94 | 12.94 | 343.0 | 343.0 | 335610.0 | 335610 | -21997.0 | -21997 |
| 5299 | 杰力 | 25.9 | 25.9 | 777.0 | 777.0 | 2531005.0 | 2531005 | 198691.0 | 198691 |
| 6585 | 鼎基 | 66.0 | 66.0 | 3960.0 | 3960.0 | 6798024.0 | 6798024 | 428394.0 | 428394 |
| 6691 | 洋基工程 | 174.99 | 174.99 | 5132.0 | 5132.0 | 13080043.0 | 13080043 | 865449.0 | 865449 |
| 6909 | 創控 | 54.6 | 54.6 | 3077.0 | 3077.0 | 928062.0 | 928062 | 144565.0 | 144565 |
| 6951 | 青新-創 | 71.3 | 71.3 | 2852.0 | 2852.0 | 1111170.0 | 1111170 | 222841.0 | 222841 |
| 6995 | 野獸國 | 68.0 | 68.0 | 1438.0 | 1438.0 | 3520846.0 | 3520846 | -72462.0 | -72462 |
| 7507 | 環拓科技 | 21.6 | 21.6 | 2056.0 | 2056.0 | 1002005.0 | 1002005 | 108618.0 | 108618 |
| 7756 | 多那之國際 | 85.0 | 85.0 | 1790.0 | 1790.0 | 3656920.0 | 3656920 | 200906.0 | 200906 |

## Hypothesis Check: Pre-REG Data vs Strategic Board Merge

- Companies with pre-REG 1Y sequence: 22
- Keyword hits ('strategic'/'new board') in that group: 0
- Ratio in that group: 0.0
- Companies without pre-REG 1Y sequence: 1022
- Keyword hits ('strategic'/'new board') in non-pre group: 0
- Ratio in non-pre group: 0.0

> Note: this is a keyword-based exploratory test, not causal proof.