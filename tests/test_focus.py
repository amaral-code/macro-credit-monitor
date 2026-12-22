import numpy as np
import pandas as pd
import pytest

from analysis import focus

MONTHS = pd.date_range("2010-01-01", "2020-12-01", freq="MS")


def test_twelve_months_compounds():
    out = focus.twelve_months(pd.Series(1.0, index=MONTHS))
    assert out.iloc[0] == pytest.approx((1.01**12 - 1) * 100)
    assert out.index[0] == pd.Timestamp("2010-12-01")


def test_forecast_is_compared_with_the_months_it_covers():
    """Prices rise only in June 2015. A survey sees it if June is between its own month and eleven months later."""
    ipca = pd.Series(0.0, index=MONTHS)
    ipca["2015-06-01"] = 5.0
    survey = pd.DataFrame({"date": MONTHS + pd.Timedelta(days=27), "median": 0.0})
    d = focus.inflation_errors(survey, ipca, pd.Series([3.0], index=[pd.Timestamp("2010-01-01")])).set_index("month")
    assert d.actual[d.actual > 1].index.tolist() == pd.date_range("2014-07-01", "2015-06-01", freq="MS").tolist()
    # the simple rule may only use months already published: June appears in it from July on
    assert d.naive[d.naive > 1].index.min() == pd.Timestamp("2015-07-01")


def selic_case():
    """Meetings every 45 days. The rate goes from 10 to 12 on the meeting R4/2016."""
    dates = {f"R{k}/{y}": pd.Timestamp(f"{y}-01-20") + pd.Timedelta(days=45 * (k - 1)) for y in (2015, 2016, 2017) for k in range(1, 9)}
    days = pd.bdate_range("2014-01-01", "2016-12-30")
    survey = pd.DataFrame([{"date": d, "meeting": m, "median": 11.0} for m, day in dates.items() for d in days if d <= day and (day - d).days < 500])
    selic = pd.Series(10.0, index=pd.date_range("2014-01-01", "2017-01-30"))
    selic[dates["R4/2016"] + pd.Timedelta(days=1):] = 12.0
    return survey, selic, dates


def test_selic_uses_the_meeting_one_year_ahead():
    survey, selic, dates = selic_case()
    d = focus.selic_errors(survey, selic).set_index("month")
    row = d.loc["2015-05-01"]
    assert row.meeting == "R4/2016"
    assert (row.focus, row.actual, row.naive) == (11.0, 12.0, 10.0)


def test_meetings_not_held_yet_have_no_result():
    survey, selic, _ = selic_case()
    d = focus.selic_errors(survey, selic)
    assert d[d.meeting.str.endswith("2017")].actual.isna().all()
    assert d[d.meeting.str.endswith("2016")].actual.notna().all()


def test_score_finds_a_planted_bias():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"actual": 5 + rng.normal(0, 0.5, 200), "focus": 4.0, "naive": 5.0})
    s = focus.score(d)
    assert s["bias_low"] < 1 < s["bias_high"]
    assert s["bias"] == pytest.approx(1, abs=0.15)
    assert focus.gain(d, "naive")["points"] < 0


def test_range_only_uses_errors_already_known():
    n = 120
    dates = pd.date_range("2005-01-31", periods=n, freq="ME")
    d = pd.DataFrame({"date": dates, "end": dates + pd.DateOffset(months=11), "focus": 5.0, "actual": 6.0})
    d.loc[80:, "actual"] = 50.0  # a shock that nobody could know before it was published
    out, _ = focus.spread(d, first=24)
    assert out.high[:92].dropna().eq(6.0).all()
    assert out.high.iloc[-1] > 6
