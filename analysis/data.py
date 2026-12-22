"""Reads the stored Parquet files with DuckDB."""

from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def read(name: str, data: Path = DATA) -> pd.DataFrame:
    return duckdb.sql(f"select * exclude (year) from read_parquet('{(data / name).as_posix()}/*/data.parquet', hive_partitioning = true) order by all").df()


def series(sgs: pd.DataFrame, code: int) -> pd.Series:
    """One SGS series, indexed by date."""
    return sgs[sgs.code == code].set_index("date").value.sort_index()


def last_of_month(df: pd.DataFrame) -> pd.DataFrame:
    """The last survey of each month, with the month as a column."""
    return df.assign(month=df.date.dt.to_period("M").dt.to_timestamp()).sort_values("date").drop_duplicates("month", keep="last").reset_index(drop=True)
