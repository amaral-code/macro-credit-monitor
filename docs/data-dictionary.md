# Data dictionary

## `data/sgs/year=YYYY/data.parquet`

| Column | Meaning |
|---|---|
| `code` | Series number in SGS |
| `date` | First day of the month, or the day in daily series |
| `value` | Value in the unit below |

| Code | Series | Accepted values |
|---|---|---|
| 433 | IPCA, monthly change (%) | -3 to 5 |
| 432 | Selic target (% a year) | 1 to 50 |
| 1 | US dollar, sale (R$) | 1 to 15 |
| 13521 | Inflation target (% a year) | 1 to 10 |
| 24369 | Unemployment (%) | 2 to 20 |
| 20714 | Average rate, all credit (% a year) | 5 to 80 |
| 21082 | Loans over 90 days late, all credit (%) | 0.5 to 20 |
| 22022 | Credit card, revolving: rate (% a year) | 3 to 1000 |
| 21127 | Credit card, revolving: over 90 days late (%) | 0 to 90 |
| 20741 | Overdraft: rate (% a year) | 3 to 1000 |
| 21113 | Overdraft: over 90 days late (%) | 0 to 90 |
| 22023 | Credit card, instalments: rate (% a year) | 3 to 1000 |
| 21128 | Credit card, instalments: over 90 days late (%) | 0 to 90 |
| 20742 | Personal loan: rate (% a year) | 3 to 1000 |
| 21114 | Personal loan: over 90 days late (%) | 0 to 90 |
| 20744 | Payroll loan, private sector: rate (% a year) | 3 to 1000 |
| 21116 | Payroll loan, private sector: over 90 days late (%) | 0 to 90 |
| 20749 | Vehicle: rate (% a year) | 3 to 1000 |
| 21121 | Vehicle: over 90 days late (%) | 0 to 90 |
| 20746 | Payroll loan, retirees (INSS): rate (% a year) | 3 to 1000 |
| 21118 | Payroll loan, retirees (INSS): over 90 days late (%) | 0 to 90 |
| 20745 | Payroll loan, public sector: rate (% a year) | 3 to 1000 |
| 21117 | Payroll loan, public sector: over 90 days late (%) | 0 to 90 |
| 20774 | Mortgage: rate (% a year) | 3 to 1000 |
| 21151 | Mortgage: over 90 days late (%) | 0 to 90 |

## `data/focus_inflation/`: expected IPCA for the next 12 months

| Column | Meaning |
|---|---|
| `date` | Day of the survey |
| `median`, `sd` | Median and standard deviation of the answers, smoothed series, % |
| `answers` | Institutions that answered (empty in the first years) |

## `data/focus_selic/`: expected Selic rate by Copom meeting

| Column | Meaning |
|---|---|
| `date` | Day of the survey |
| `meeting` | `R1/2027` is the first meeting of 2027 |
| `median`, `sd` | % a year |

## `data/revisions.csv`

Created when the source changes a stored value: `seen_on`, `table`, `key`, `old`, `new`.
