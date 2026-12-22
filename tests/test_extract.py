from datetime import date

import pandas as pd
import pytest

from extract import bcb
from extract.catalog import SERIES, Series

TODAY = date(2026, 12, 22)
MONTHLY = Series(433, "test", 2000, 75, -3, 5)


class Answer:
    def __init__(self, body, status=200):
        self.body, self.status_code = body, status

    def json(self):
        if isinstance(self.body, str):
            raise ValueError("not JSON")
        return self.body


class FakeBank:
    """Answers like the Central Bank: SGS dates as dd/mm/yyyy and numbers as text; Focus as OData."""

    def __init__(self, change=None, empty=()):
        self.change, self.empty, self.urls = change or {}, empty, []

    def get(self, url, timeout):
        self.urls.append(url)
        if "bcdata.sgs" in url:
            code = int(url.split("sgs.")[1].split("/")[0])
            first, last = int(url.split("dataInicial=")[1][6:10]), int(url.split("dataFinal=")[1][6:10])
            assert last - first < 10, "the real API refuses more than ten years"
            series = next(s for s in SERIES if s.code == code)
            days = [d for d in pd.date_range("2025-01-01", "2026-12-01", freq="MS").append(pd.DatetimeIndex(["2026-12-21"])) if first <= d.year <= last]
            return Answer([] if code in self.empty else [{"data": f"{d:%d/%m/%Y}", "valor": str(self.change.get((code, f"{d:%Y-%m-%d}"), (series.low + series.high) / 2))} for d in days])
        year = int(url.split("ge%20'")[1][:4])
        if year < 2025:
            return Answer({"value": []})
        row = {"Data": f"{year}-12-18", "Mediana": 5.0, "DesvioPadrao": 0.5, "numeroRespondentes": 100, "Reuniao": "R1/2027"}
        return Answer({"value": [row]})


def test_second_run_adds_nothing(tmp_path):
    first = bcb.update(TODAY, tmp_path, FakeBank())
    files = {f: f.stat().st_mtime_ns for f in tmp_path.rglob("*.parquet")}
    second = bcb.update(TODAY, tmp_path, FakeBank())
    assert first["sgs"]["added"] > 0
    assert all(t["added"] == 0 and t["revised"] == 0 for t in second.values())
    assert files == {f: f.stat().st_mtime_ns for f in tmp_path.rglob("*.parquet")}
    assert not (tmp_path / "revisions.csv").exists()


def test_revised_value_is_replaced_and_recorded(tmp_path):
    bcb.update(TODAY, tmp_path, FakeBank())
    bcb.update(TODAY, tmp_path, FakeBank(change={(433, "2026-10-01"): 0.77}))
    log = pd.read_csv(tmp_path / "revisions.csv")
    assert log[["table", "key", "old", "new"]].values.tolist() == [["sgs", "433 2026-10-01", 1.0, 0.77]]
    now = bcb.stored("sgs", tmp_path)
    assert now[(now.code == 433) & (now.date == "2026-10-01")].value.tolist() == [0.77]


def test_empty_series_stops_and_writes_nothing(tmp_path):
    with pytest.raises(bcb.SourceError, match="21116 .*empty answer"):
        bcb.update(TODAY, tmp_path, FakeBank(empty=(21116,)))
    assert not list(tmp_path.rglob("*"))


@pytest.mark.parametrize(("rows", "message"), [
    ([("2026-11-01", 50.0)], "value outside"),
    ([("2026-11-01", None)], "not a number"),
    ([("2026-11-01", 1.0), ("2026-11-01", 1.0)], "repeated date"),
    ([("2026-05-01", 1.0)], "days old"),
])
def test_bad_answers_are_named(rows, message):
    df = pd.DataFrame(rows, columns=["date", "value"]).assign(date=lambda d: pd.to_datetime(d.date), value=lambda d: d.value.astype(float))
    assert any(message in p for p in bcb.validate(MONTHLY, df, TODAY))


def test_html_with_status_200_is_tried_again():
    class Unstable:
        answers = [Answer("<html>"), Answer(None, 504), Answer([1])]

        def get(self, url, timeout):
            return self.answers.pop(0)

    assert bcb.get("http://test", Unstable(), wait=0) == [1]


def test_gives_up_with_a_clear_message():
    class Down:
        def get(self, url, timeout):
            return Answer(None, 503)

    with pytest.raises(bcb.SourceError, match="HTTP 503 after 2 tries"):
        bcb.get("http://test", Down(), tries=2, wait=0)
