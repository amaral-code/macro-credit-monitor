"""What each kind of loan costs and how much of it is late."""

import pandas as pd

from analysis.data import series
from extract.catalog import LOANS


def loans(sgs: pd.DataFrame, month: pd.Timestamp, selic: pd.Series) -> pd.DataFrame:
    """Rate, late payments and their change in twelve months."""
    before = month - pd.DateOffset(years=1)
    base = selic.asof(month + pd.offsets.MonthEnd(0))
    rows = []
    for name, (rate_code, late_code) in LOANS.items():
        rate, late = series(sgs, rate_code), series(sgs, late_code)
        rows.append({"loan": name, "rate": rate[month], "rate_change": rate[month] - rate[before], "over_selic": rate[month] - base, "late": late[month], "late_change": late[month] - late[before]})
    return pd.DataFrame(rows).sort_values("rate", ascending=False, ignore_index=True)

