"""How far the Focus survey missed inflation and the Selic rate twelve months ahead.

Error = what happened - what was expected. Positive means the market expected too little.
Each rule only uses what was public on the day of the survey.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm

from analysis.data import last_of_month


def twelve_months(ipca: pd.Series) -> pd.Series:
    """Inflation accumulated over the twelve months that END in each month."""
    return (((1 + ipca / 100).rolling(12).apply(np.prod, raw=True) - 1) * 100).dropna()


def inflation_errors(survey: pd.DataFrame, ipca: pd.Series, target: pd.Series, offset: int = 0) -> pd.DataFrame:
    """The survey in month m covers m to m+11: the IPCA of m is only published in m+1.

    offset=1 moves the window one month ahead, to check that the choice does not decide the result.
    """
    done = twelve_months(ipca)
    goal = target.groupby(target.index.year).last()
    d = last_of_month(survey)[["date", "month", "median"]].rename(columns={"median": "focus"})
    d["end"] = d.month + pd.DateOffset(months=11 + offset)
    d["actual"] = d.end.map(done)
    d["naive"] = (d.month - pd.DateOffset(months=1)).map(done)  # last twelve months already published
    d["target"] = d.end.dt.year.map(goal).fillna(goal.iloc[-1])
    return d


def selic_errors(survey: pd.DataFrame, selic: pd.Series, months: int = 12) -> pd.DataFrame:
    """Expected rate for the Copom meeting closest to twelve months ahead.

    The survey stops asking about a meeting on the day it happens, so its last date is the date of the meeting.
    """
    dates = survey.groupby("meeting").date.max()
    happened = dates < survey.date.max() - pd.Timedelta(days=5)
    for name in dates.index[~happened].sort_values(key=lambda x: x.str[3:] + x.str[1]):
        dates[name] = dates[f"{name[:3]}{int(name[3:]) - 1}"] + pd.Timedelta(days=364)  # not held yet: same week as one year before
    d = survey.assign(meeting_date=survey.meeting.map(dates)).dropna(subset="meeting_date")
    last_days = last_of_month(survey[["date"]].drop_duplicates()).date
    d = d[d.date.isin(last_days)].assign(gap=lambda x: ((x.meeting_date - x.date).dt.days - months * 30.44).abs())
    d = d.sort_values("gap").drop_duplicates("date").query("gap <= 30").sort_values("date", ignore_index=True)
    after = [selic.asof(x + pd.Timedelta(days=6)) if happened[name] else np.nan for x, name in zip(d.meeting_date, d.meeting, strict=True)]
    month = d.date.dt.to_period("M").dt.to_timestamp()
    return pd.DataFrame({"date": d.date, "month": month, "end": d.meeting_date, "meeting": d.meeting, "focus": d["median"], "actual": after, "naive": [selic.asof(x) for x in d.date]})


def score(d: pd.DataFrame, rule: str = "focus") -> dict:
    """Mean error with an interval that accepts overlapping windows (Newey-West, 12 lags)."""
    x = d.dropna(subset=["actual", rule])
    error = x.actual - x[rule]
    fit = sm.OLS(error.to_numpy(), np.ones(len(error))).fit(cov_type="HAC", cov_kwds={"maxlags": 12}, use_t=True)
    low, high = fit.conf_int()[0]
    return {"n": len(x), "bias": float(error.mean()), "bias_low": float(low), "bias_high": float(high), "mae": float(error.abs().mean()), "too_low": float((error > 0).mean())}


def gain(d: pd.DataFrame, rule: str) -> dict:
    """How much smaller the survey's absolute error is than the rule's, with the same kind of interval."""
    x = d.dropna(subset=["actual", rule, "focus"])
    diff = (x.actual - x[rule]).abs() - (x.actual - x.focus).abs()
    fit = sm.OLS(diff.to_numpy(), np.ones(len(diff))).fit(cov_type="HAC", cov_kwds={"maxlags": 12}, use_t=True)
    low, high = fit.conf_int()[0]
    return {"points": float(diff.mean()), "low": float(low), "high": float(high)}


def by_phase(d: pd.DataFrame) -> pd.DataFrame:
    """Error when the rate went up, down or stayed within half a point during the twelve months."""
    x = d.dropna(subset=["actual"]).assign(change=lambda t: t.actual - t.naive, error=lambda t: t.actual - t.focus)
    x["phase"] = np.select([x.change > 0.5, x.change < -0.5], ["up", "down"], "flat")
    return x.groupby("phase").agg(n=("error", "size"), change=("change", "mean"), error=("error", "mean"), mae=("error", lambda e: e.abs().mean())).reset_index()


def spread(d: pd.DataFrame, level: float = 0.8, first: int = 60) -> tuple[pd.DataFrame, float]:
    """Range around each survey made from the errors already known on that day, and how often it held."""
    x = d.sort_values("date").reset_index(drop=True)
    error = x.actual - x.focus
    low, high = np.full(len(x), np.nan), np.full(len(x), np.nan)
    for i, day in enumerate(x.date):
        known = error[(x.end + pd.DateOffset(months=1) < day) & error.notna()]
        if len(known) >= first:
            low[i], high[i] = x.focus[i] + np.quantile(known, [(1 - level) / 2, (1 + level) / 2])
    x["low"], x["high"] = low, high
    tested = x.dropna(subset=["actual", "low"])
    return x, float(tested.actual.between(tested.low, tested.high).mean())
