"""Updates data/ from the Central Bank of Brazil: SGS (time series) and Focus (market expectations).

Runs every day. Only the current and the previous year are requested when older years are already stored, and nothing is
written unless every answer passes the checks. Values that the source changed are recorded in data/revisions.csv.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from extract.catalog import SERIES, Series

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"
FOCUS = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
KEYS = {"sgs": ["code", "date"], "focus_inflation": ["date"], "focus_selic": ["date", "meeting"]}


class SourceError(Exception):
    pass


def get(url: str, session=requests, tries: int = 5, wait: float = 3) -> object:
    """The API fails now and then and sometimes answers an HTML page with status 200."""
    problem = ""
    for attempt in range(tries):
        try:
            answer = session.get(url, timeout=60)
            if answer.status_code == 200:
                return answer.json()
            problem = f"HTTP {answer.status_code}"
        except (requests.RequestException, ValueError) as error:
            problem = type(error).__name__
        time.sleep(wait * 2**attempt)
    raise SourceError(f"{url}: {problem} after {tries} tries")


def sgs(series: Series, first_year: int, today: date, session=requests) -> pd.DataFrame:
    """Daily series accept at most ten years per request."""
    rows = []
    for start in range(max(first_year, series.first_year), today.year + 1, 9):
        end = min(start + 8, today.year)
        rows += get(f"{SGS.format(code=series.code)}?formato=json&dataInicial=01/01/{start}&dataFinal=31/12/{end}", session)
    df = pd.DataFrame(rows, columns=["data", "valor"])
    out = pd.DataFrame({"code": series.code, "date": pd.to_datetime(df.data, format="%d/%m/%Y"), "value": pd.to_numeric(df.valor)})
    return out[out.date <= pd.Timestamp(today)]  # the Selic target is published for future days too


def focus(resource: str, where: str, columns: dict, first_year: int, today: date, session=requests) -> pd.DataFrame:
    parts = []
    for year in range(first_year, today.year + 1):
        condition = f"{where} and Data ge '{year}-01-01' and Data le '{year}-12-31'".replace(" ", "%20")
        parts += get(f"{FOCUS}{resource}?$format=json&$top=100000&$select={','.join(columns)}&$filter={condition}", session)["value"]
    df = pd.DataFrame(parts, columns=list(columns)).rename(columns=columns)
    return df.assign(date=pd.to_datetime(df.date))


def validate(series: Series, df: pd.DataFrame, today: date) -> list[str]:
    if df.empty:
        return [f"{series.code} {series.name}: empty answer"]
    problems = []
    if df.value.isna().any():
        problems.append("value is not a number")
    if df.date.duplicated().any():
        problems.append("repeated date")
    if not df.value.dropna().between(series.low, series.high).all():
        problems.append(f"value outside {series.low} to {series.high}")
    age = (pd.Timestamp(today) - df.date.max()).days
    if age > series.max_age_days:
        problems.append(f"last value is {age} days old")
    return [f"{series.code} {series.name}: {p}" for p in problems]


def validate_focus(name: str, df: pd.DataFrame, today: date) -> list[str]:
    if df.empty:
        return [f"{name}: empty answer"]
    problems = []
    if df.duplicated(KEYS[name]).any():
        problems.append("repeated key")
    if not df["median"].between(-1, 40).all():
        problems.append("median outside -1 to 40")
    if (age := (pd.Timestamp(today) - df.date.max()).days) > 20:
        problems.append(f"last survey is {age} days old")
    return [f"{name}: {p}" for p in problems]


def stored(name: str, data: Path) -> pd.DataFrame:
    files = sorted((data / name).glob("year=*/data.parquet"))
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else pd.DataFrame()


def merge(old: pd.DataFrame, new: pd.DataFrame, keys: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """New values win. Returns the full table and the values that changed. Running twice changes nothing."""
    if old.empty:
        return new.sort_values(keys, ignore_index=True), pd.DataFrame()
    value = [c for c in new.columns if c not in keys][0]
    both = old.merge(new, on=keys, suffixes=("_old", "_new"))
    changed = both[(both[f"{value}_old"] - both[f"{value}_new"]).abs() > 1e-9]
    full = pd.concat([old, new], ignore_index=True).drop_duplicates(keys, keep="last").sort_values(keys, ignore_index=True)
    return full, changed[[*keys, f"{value}_old", f"{value}_new"]].rename(columns={f"{value}_old": "old", f"{value}_new": "new"})


def save(name: str, df: pd.DataFrame, data: Path) -> None:
    """One file per year: closed years are not written again, so the repository grows slowly."""
    for year, part in df.groupby(df.date.dt.year):
        path = data / name / f"year={year}" / "data.parquet"
        part = part.reset_index(drop=True)
        if path.exists() and pd.read_parquet(path).equals(part):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        part.to_parquet(path, index=False, compression="zstd")


def update(today: date, data: Path = DATA, session=requests) -> dict:
    old = {name: stored(name, data) for name in KEYS}
    known = set(old["sgs"].code.unique()) if len(old["sgs"]) else set()
    start = {name: 2000 if t.empty else today.year - 1 for name, t in old.items()}

    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda s: sgs(s, today.year - 1 if s.code in known and s.max_age_days < 400 else 2000, today, session), SERIES))
        inflation = pool.submit(focus, "ExpectativasMercadoInflacao12Meses", "Indicador eq 'IPCA' and Suavizada eq 'S' and baseCalculo eq 0",
                                {"Data": "date", "Mediana": "median", "DesvioPadrao": "sd", "numeroRespondentes": "answers"}, max(2001, start["focus_inflation"]), today, session)
        selic = pool.submit(focus, "ExpectativasMercadoSelic", "baseCalculo eq 0", {"Data": "date", "Reuniao": "meeting", "Mediana": "median", "DesvioPadrao": "sd"},
                            max(2004, start["focus_selic"]), today, session)
        new = {"focus_inflation": inflation.result(), "focus_selic": selic.result()}

    problems = [p for s, df in zip(SERIES, answers, strict=True) for p in validate(s, df, today)]
    problems += [p for name, df in new.items() for p in validate_focus(name, df, today)]
    if problems:
        raise SourceError("nothing was written\n  " + "\n  ".join(problems))
    new["sgs"] = pd.concat(answers, ignore_index=True)

    summary, revisions = {}, []
    for name, keys in KEYS.items():
        full, changed = merge(old[name], new[name], keys)
        if len(full) < len(old[name]):
            raise SourceError(f"{name}: the new table is smaller than the stored one")
        save(name, full, data)
        summary[name] = {"rows": len(full), "added": len(full) - len(old[name]), "revised": len(changed)}
        if len(changed):
            key = changed[keys].astype(str).agg(" ".join, axis=1)
            revisions.append(pd.DataFrame({"seen_on": today.isoformat(), "table": name, "key": key, "old": changed.old, "new": changed.new}))
    if revisions:
        path = data / "revisions.csv"
        pd.concat(revisions).to_csv(path, mode="a", header=not path.exists(), index=False, lineterminator="\n")
    return summary


def main() -> None:
    try:
        for name, counts in update(date.today()).items():
            print(name, counts)
    except SourceError as error:
        sys.exit(f"update stopped: {error}")


if __name__ == "__main__":
    main()
