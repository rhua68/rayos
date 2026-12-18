"""Shared engine context and small time helpers."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from ..pms.adapter import PMSAdapter

OPEN = time(8, 0)
CLOSE = time(17, 0)
GRID = timedelta(minutes=15)
DAY_MINUTES = 9 * 60


@dataclass
class Ctx:
    session: Session
    pms: PMSAdapter
    now: datetime

    @property
    def office_id(self) -> int:
        return self.pms.office_id

    @property
    def today(self) -> date:
        return self.now.date()


def holidays(year: int) -> set[date]:
    """Days the office is closed: New Year's, July 4, Thanksgiving, Christmas Eve and Day, New Year's Eve."""
    nov1 = date(year, 11, 1)
    thanksgiving = nov1 + timedelta(days=(3 - nov1.weekday()) % 7 + 21)
    return {date(year, 1, 1), date(year, 7, 4), thanksgiving, date(year, 12, 24), date(year, 12, 25), date(year, 12, 31)}


def is_open(d: date) -> bool:
    return d.weekday() < 5 and d not in holidays(d.year)


def business_days(start: date, n: int) -> list[date]:
    """start itself (the demo always has a today), then the next n days the office is open."""
    days, d = [start], start
    while len(days) < n + 1:
        d += timedelta(days=1)
        if is_open(d):
            days.append(d)
    return days


def day_bounds(d: date) -> tuple[datetime, datetime]:
    return datetime.combine(d, OPEN), datetime.combine(d, CLOSE)


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def ceil_to_grid(t: datetime) -> datetime:
    minutes = t.hour * 60 + t.minute
    step = int(GRID.total_seconds() // 60)
    rounded = -(-minutes // step) * step
    return datetime.combine(t.date(), time()) + timedelta(minutes=rounded)
