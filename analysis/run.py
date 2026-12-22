"""Runs the study up to a fixed date and writes results/. The dashboard uses the same code with the newest data."""

import json

import pandas as pd

from analysis import credit, focus
from analysis.data import DATA, ROOT, read, series

RESULTS = ROOT / "results"
STUDY_DAY = pd.Timestamp("2026-12-18")  # last survey used in the README
LAST_TEN = pd.Timestamp("2016-01-01")


def study(until: pd.Timestamp | None = None, data=DATA) -> dict:
    """Every table and number. With `until`, only what was dated up to that day."""
    sgs, inflation, meetings = (read(name, data) for name in ("sgs", "focus_inflation", "focus_selic"))
    if until is not None:
        sgs, inflation, meetings = (t[t.date <= until] for t in (sgs, inflation, meetings))
    ipca, selic, target = series(sgs, 433), series(sgs, 432), series(sgs, 13521)
    prices, prices_cover = focus.spread(focus.inflation_errors(inflation, ipca, target))
    rate, rate_cover = focus.spread(focus.selic_errors(meetings, selic))
    recent = {"prices": prices[prices.date >= LAST_TEN], "rate": rate[rate.date >= LAST_TEN]}
    month = series(sgs, 21116).index.max()
    loans = credit.loans(sgs, month, selic)
    private = loans.set_index("loan").loc["Payroll loan, private sector"]
    phases = focus.by_phase(rate)
    numbers = {
        "surveys_until": f"{inflation.date.max():%Y-%m-%d}", "ipca_until": f"{ipca.index.max():%Y-%m}", "credit_until": f"{month:%Y-%m}",
        "now": {"ipca_12m": float(focus.twelve_months(ipca).iloc[-1]), "selic": float(selic.iloc[-1]), "unemployment": float(series(sgs, 24369).iloc[-1]),
                "inflation_expected": {k: float(prices.iloc[-1][k]) for k in ("focus", "low", "high")}, "selic_expected": {k: float(rate.iloc[-1][k]) for k in ("focus", "low", "high")}},
        "inflation": {"all": focus.score(prices), "last_ten_years": focus.score(recent["prices"]), "naive": focus.score(prices, "naive"), "target": focus.score(prices, "target"),
                      "gain_over_naive": focus.gain(prices, "naive"), "gain_over_target": focus.gain(prices, "target"),
                      "window_one_month_later": focus.score(focus.inflation_errors(inflation, ipca, target, offset=1)), "range_held": prices_cover},
        "selic": {"all": focus.score(rate), "last_ten_years": focus.score(recent["rate"]), "naive": focus.score(rate, "naive"), "gain_over_naive": focus.gain(rate, "naive"), "range_held": rate_cover,
                  "when_up": {k: float(v) for k, v in phases.set_index("phase").loc["up"].items()}, "when_down": {k: float(v) for k, v in phases.set_index("phase").loc["down"].items()}},
        "private_payroll": {k: float(v) for k, v in private.items()},
    }
    return {"numbers": numbers, "prices": prices, "rate": rate, "loans": loans, "sgs": sgs}


def rounded(value, digits: int = 4):
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    return round(value, digits) if isinstance(value, float) else value


def main() -> None:
    s = study(STUDY_DAY)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "numbers.json").write_text(json.dumps(rounded(s["numbers"]), indent=2) + "\n", encoding="utf-8", newline="\n")
    for name in ("prices", "rate", "loans"):
        s[name].to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n", date_format="%Y-%m-%d", float_format="%.4f")
    print(f"study written, surveys until {STUDY_DAY:%Y-%m-%d}")


if __name__ == "__main__":
    main()
