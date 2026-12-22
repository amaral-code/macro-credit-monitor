"""Every series the project uses, with the rules that say whether an answer is acceptable."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Series:
    code: int
    name: str
    first_year: int
    max_age_days: int  # older than this means the source stopped or the download failed
    low: float
    high: float
    daily: bool = False


SERIES = [
    Series(433, "IPCA, monthly change (%)", 2000, 75, -3, 5),
    Series(432, "Selic target (% a year)", 2000, 7, 1, 50, daily=True),
    Series(1, "US dollar, sale (R$)", 2000, 7, 1, 15, daily=True),
    Series(13521, "Inflation target (% a year)", 2000, 800, 1, 10),
    Series(24369, "Unemployment (%)", 2012, 100, 2, 20),
    Series(20714, "Average rate, all credit (% a year)", 2011, 100, 5, 80),
    Series(21082, "Loans over 90 days late, all credit (%)", 2011, 100, 0.5, 20),
]

# loan type: (rate series, delinquency series)
LOANS = {
    "Credit card, revolving": (22022, 21127),
    "Overdraft": (20741, 21113),
    "Credit card, instalments": (22023, 21128),
    "Personal loan": (20742, 21114),
    "Payroll loan, private sector": (20744, 21116),
    "Vehicle": (20749, 21121),
    "Payroll loan, retirees (INSS)": (20746, 21118),
    "Payroll loan, public sector": (20745, 21117),
    "Mortgage": (20774, 21151),
}
for loan, (rate, late) in LOANS.items():
    SERIES.append(Series(rate, f"{loan}: rate (% a year)", 2011, 100, 3, 1000))
    SERIES.append(Series(late, f"{loan}: over 90 days late (%)", 2011, 100, 0, 90))
