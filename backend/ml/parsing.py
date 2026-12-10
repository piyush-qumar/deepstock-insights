"""Parse the Screener.in CSV dumps produced by app/scraper/screener_scraper.py.

Each CSV stacks several tables (Quarterly Results, Profit & Loss, Balance Sheet,
Cash Flows, Ratios, Shareholding) under one shared header row, so the same
column (e.g. "Mar 2024") can mean a quarter in one section and a fiscal year
in another. We split rows by section and turn each metric into a time series.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

ANNUAL_SECTIONS = {
    "Profit & Loss",
    "Balance Sheet",
    "Cash Flows",
    "Ratios",
    "Shareholding Pattern (Yearly)",
}
QUARTERLY_SECTIONS = {"Quarterly Results", "Shareholding Pattern (Quarterly)"}

_MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
_PERIOD_RE = re.compile(r"^([A-Z][a-z]{2}) (\d{4})$")


def parse_number(raw) -> float:
    """'1,234' -> 1234.0, '24%' -> 24.0, '' / '-' / NaN -> nan."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return np.nan
    s = str(raw).strip().replace(",", "").replace("%", "")
    if s in ("", "-", "--"):
        return np.nan
    try:
        return float(s)
    except ValueError:
        return np.nan


def parse_period(col: str) -> tuple[int, int] | None:
    """'Mar 2024' -> (2024, 3). Anything else (TTM, '', 'Mar 20169m') -> None."""
    m = _PERIOD_RE.match(str(col).strip())
    if not m or m.group(1) not in _MONTHS:
        return None
    return int(m.group(2)), _MONTHS[m.group(1)]


@dataclass
class Company:
    symbol: str
    # section -> metric -> {fiscal_year: value}; only March year-ends are kept
    annual: dict[str, dict[str, dict[int, float]]] = field(default_factory=dict)
    # section -> metric -> {(year, month): value}
    quarterly: dict[str, dict[str, dict[tuple[int, int], float]]] = field(default_factory=dict)

    def a(self, section: str, *metrics: str, year: int) -> float:
        """First available annual value among metric aliases (banks use different names)."""
        sec = self.annual.get(section, {})
        for m in metrics:
            if m in sec:
                v = sec[m].get(year, np.nan)
                if not np.isnan(v):
                    return v
        return np.nan

    def q(self, section: str, *metrics: str, period: tuple[int, int]) -> float:
        sec = self.quarterly.get(section, {})
        for m in metrics:
            if m in sec:
                v = sec[m].get(period, np.nan)
                if not np.isnan(v):
                    return v
        return np.nan

    @property
    def fiscal_years(self) -> list[int]:
        pl = self.annual.get("Profit & Loss", {})
        years = set()
        for series in pl.values():
            years.update(y for y, v in series.items() if not np.isnan(v))
        return sorted(years)


def load_company(path: Path) -> Company:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    section_col, metric_col = df.columns[0], df.columns[1]
    periods = {c: parse_period(c) for c in df.columns[2:]}
    company = Company(symbol=path.stem)

    for _, row in df.iterrows():
        section = row[section_col].strip()
        metric = row[metric_col].strip()
        if not section or not metric:
            continue
        if section in ANNUAL_SECTIONS:
            series = {p[0]: parse_number(row[c]) for c, p in periods.items() if p and p[1] == 3}
            company.annual.setdefault(section, {})[metric] = series
        elif section in QUARTERLY_SECTIONS:
            series = {p: parse_number(row[c]) for c, p in periods.items() if p}
            company.quarterly.setdefault(section, {})[metric] = series
    return company


def load_all(report_dir: Path) -> list[Company]:
    return [load_company(p) for p in sorted(Path(report_dir).glob("*.csv"))]
