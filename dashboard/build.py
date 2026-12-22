"""Runs the study with the newest data and writes dashboard/data.json, the only file the page reads."""

import json

import pandas as pd

from analysis.data import DATA, ROOT, series
from analysis.focus import twelve_months
from analysis.run import study
from extract.catalog import LOANS

OUT = ROOT / "dashboard" / "data.json"
PCT = {"d": 1, "suf": "%"}


def clean(values) -> list:
    return [None if pd.isna(v) else round(float(v), 2) for v in values]


def expected_and_actual(d: pd.DataFrame, realised: pd.Series, months: int) -> dict:
    """Both lines on the month being forecast: a perfect survey would cover the realised line."""
    d = d.assign(target_month=d.month + pd.DateOffset(months=months)).set_index("target_month")
    d = d[d.index >= "2010-01-01"]
    axis = pd.date_range(d.index.min(), d.index.max(), freq="MS")
    d = d.reindex(axis)
    return {"x": [f"{m:%Y-%m}" for m in axis], "series": [
        {"name": "What happened", "y": clean(realised.reindex(axis))},
        {"name": "Expected a year before", "y": clean(d.focus), "lo": clean(d.low), "hi": clean(d.high)}]}


def build(data=DATA) -> dict:
    s = study(data=data)
    n, prices, rate, sgs = s["numbers"], s["prices"], s["rate"], s["sgs"]
    now, private = n["now"], n["private_payroll"]
    ipca, selic = twelve_months(series(sgs, 433)), series(sgs, 432).resample("MS").last()
    error = prices.assign(error=prices.actual - prices.focus).groupby(prices.date.dt.year).error.mean().dropna()
    late = pd.DataFrame({name: series(sgs, LOANS[name][1]) for name in ("Payroll loan, private sector", "Personal loan", "Vehicle", "Payroll loan, public sector")}).loc["2015":]
    i, r = now["inflation_expected"], now["selic_expected"]
    return {
        "title": "Can a bank plan the year with the Focus survey?",
        "question": "The planning team of a bank sets inflation and interest rate for the budget, and the price of each kind of loan. How far can it trust the market survey, and which loans are getting worse?",
        "answer": f"Use the survey, but not as a single number. It expects inflation of {i['focus']:.1f}% in the next 12 months; judging by its past errors, plan for {i['low']:.1f}% to {i['high']:.1f}%. "
                  f"In credit, watch payroll loans in the private sector: {private['late']:.1f}% is over 90 days late, {private['late_change']:+.1f} points in a year.",
        "kpis": [
            {"label": "Inflation, 12 months", "value": f"{now['ipca_12m']:.2f}%", "note": f"IPCA to {n['ipca_until']}"},
            {"label": "Selic rate", "value": f"{now['selic']:.2f}%", "note": f"market expects {r['focus']:.2f}% in a year"},
            {"label": "Focus misses inflation by", "value": f"{n['inflation']['all']['mae']:.1f} pp", "note": "average since 2001, 12 months ahead"},
            {"label": "Unemployment", "value": f"{now['unemployment']:.1f}%", "note": "IBGE, quarterly average"},
        ],
        "charts": [
            {"title": "Inflation: expected a year before, and what happened", "subtitle": "12-month IPCA. The band holds the survey's own past errors (80%)", "type": "line", "wide": True, "format": PCT, "data": expected_and_actual(prices, ipca, 11),
             "note": f"When tested on later years the 80% band held {n['inflation']['range_held']:.0%} of the time, so treat it as a little narrow."},
            {"title": "Selic: expected a year before, and what happened", "subtitle": "% a year, for the Copom meeting closest to 12 months ahead", "type": "line", "wide": True, "format": PCT, "data": expected_and_actual(rate, selic, 12)},
            {"title": "By how much inflation was missed", "subtitle": "Average error by year of the survey, points. Above zero: expected too little", "type": "bar", "diverging": True, "format": {"d": 1, "suf": " pp"},
             "data": {"rows": [{"label": str(y), "v": [round(float(v), 2)]} for y, v in error.loc[2008:].items()]}},
            {"title": "Loans over 90 days late", "subtitle": "Share of the balance of each loan", "type": "line", "format": PCT, "data": {"x": [f"{m:%Y-%m}" for m in late.index], "series": [{"name": c, "y": clean(late[c])} for c in late]},
             "note": "The line for private payroll loans fell in 2025 partly because new loans, not yet late, made the balance grow."},
            {"title": "What each loan costs and how much is late", "subtitle": f"{n['credit_until']}; changes in 12 months, in points", "type": "table", "wide": True,
             "data": {"cols": ["Loan", "Rate a year", "Change", "Above the Selic", "Late", "Change"], "rows": [[x.loan, *(round(v, 1) for v in (x.rate, x.rate_change, x.over_selic, x.late, x.late_change))] for x in s["loans"].itertuples()],
                      "formats": [{}, PCT, {"d": 1, "suf": " pp"}, {"d": 1, "suf": " pp"}, PCT, {"d": 1, "suf": " pp"}]}},
        ],
        "source": f"Central Bank of Brazil (SGS and Focus). Updated by a daily job; surveys until {n['surveys_until']}, credit until {n['credit_until']}.",
        "repo": "https://github.com/amaral-code/macro-credit-monitor",
    }


def main() -> None:
    OUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("dashboard/data.json written")


if __name__ == "__main__":
    main()
