# Focus survey and credit monitor: can a bank plan the year with market forecasts?

**Which inflation and interest rate should the planning team of a bank put in the budget, and which loan prices need review?** The metrics that move are the error of the budget and the share of loans in arrears.

[**Open the dashboard**](https://amaral-code.github.io/macro-credit-monitor/), updated every working day by a scheduled job · [Decisions and limits](docs/decisions.md) · [Resumo em português](#resumo-em-português)

[![Daily update](https://github.com/amaral-code/macro-credit-monitor/actions/workflows/daily.yml/badge.svg)](https://github.com/amaral-code/macro-credit-monitor/actions/workflows/daily.yml) [![CI](https://github.com/amaral-code/macro-credit-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/macro-credit-monitor/actions/workflows/ci.yml)

![Dashboard: inflation expected a year before and what happened](docs/images/dashboard.png)

## Executive summary

Study with surveys from November 2001 to December 18, 2026. The dashboard has newer numbers.

1. **Focus misses inflation by 1.8 points on average, 12 months ahead.** It was too low by 1.0 points on average (95% interval: 0.2 to 1.9). Most of this comes from 2002, 2015 and 2020–2021. In the last ten years the average miss was the same size (1.8) but the tilt is no longer clear.
2. **It is still the best simple option.** Repeating the last 12 months misses by 2.4 points and using the official target by 2.3. For the Selic rate the survey misses by 2.1 points, against 2.9 for "the rate stays as it is".
3. **Payroll loans in the private sector are getting worse while the rate falls.** Loans over 90 days late went from 5.2% to 10.8% in 12 months, and the average rate from 59.0% to 54.9% a year.

**Recommendation:** put a range in the budget, not a number. The survey says 5.5% for the next 12 months; its own past errors say 4.0% to 9.6%. Test the plan at the top of the range. In credit, stop cutting the rate of private payroll loans until late payments stop rising.

## How it works

```
Central Bank APIs → checks → Parquet by year (in the repository) → DuckDB + Python → dashboard
      ↑ GitHub Actions, every working day at 10:30 (Brasília)
```

- **Fails loudly.** Nothing is written if one of the 25 series comes back empty, old, repeated or out of range. GitHub sends an e-mail when the job fails.
- **Safe to run twice.** The second run changes no file.
- **Keeps the history.** Each day with news is a commit. If the Central Bank changes an old value, `data/revisions.csv` records the old and the new one.

| Folder | What is there |
|---|---|
| `extract/` | Catalogue of series with their limits, download, checks and update |
| `data/` | Parquet files, one per table and year |
| `analysis/` | Focus error, simple rules, range, cost of credit |
| `dashboard/` | Static page published on GitHub Pages |
| `results/` | Study with a fixed end date: every number quoted here |

## Run it

Python 3.13, no login. About 40 seconds.

```
pip install -r requirements.txt
python run.py
pytest
```

## Limits

- **Forecasts overlap.** Two surveys one month apart share 11 of the 12 months they forecast. There are 289 surveys but only 24 separate years, so the intervals are wide (Newey–West, 12 lags).
- The range was tested on years it had not seen: the 80% band held 74% of the time. It is a little narrow.
- The Selic error is larger in cycles of rising rates (2.6 points on average), but nobody knows in advance that a cycle is starting.
- Late payments are a share of the balance. In 2025 new loans made the balance of private payroll loans grow and the share fall; part of the rise in 2026 is those loans getting older.
- Average rates come from different customers in each kind of loan. They do not say what one customer pays.

## Data

Central Bank of Brazil: [SGS](https://www3.bcb.gov.br/sgspub/) (inflation, Selic, credit) and [Focus expectations](https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado). First extraction on 2026-12-22. Codes and columns: [data dictionary](docs/data-dictionary.md).

## Resumo em português

**Pergunta:** que inflação e que Selic um banco deve usar no orçamento, e que preço de crédito precisa ser revisto?

- O Focus erra a inflação de 12 meses em 1,8 ponto, em média, e desde 2001 errou mais para baixo. Nos últimos dez anos o erro tem o mesmo tamanho, sem lado claro.
- Mesmo assim, ele ganha de regras simples: repetir a inflação passada erra 2,4 pontos; usar a meta, 2,3.
- No consignado privado, o atraso acima de 90 dias subiu de 5,2% para 10,8% em 12 meses, enquanto o juro médio caiu de 59,0% para 54,9% ao ano.

**Recomendação:** usar uma faixa no orçamento. O Focus espera 5,5%; pelos erros passados, a faixa vai de 4,0% a 9,6%. No crédito, parar de reduzir o juro do consignado privado até o atraso parar de subir.

O painel se atualiza sozinho todo dia útil. Se uma série vier vazia, a rotina falha e nada é gravado.
