from datetime import date, datetime
from typing import Optional


def month_range(year: int, month: int) -> (date, date, int):
    start = date(year, month, 1)
    end_year = year + (month == 12)
    end_month = (month % 12) + 1
    end = date(end_year, end_month, 1)
    days = (end - start).days
    return start, end, days


def parse_iso(d: Optional[str]) -> Optional[date]:
    if not d:
        return None
    try:
        return datetime.fromisoformat(d[:10]).date()
    except Exception:
        return None


def overlap_days(a_start: date, a_end_excl: date, b_start: date, b_end_excl: date) -> int:
    start = max(a_start, b_start)
    end = min(a_end_excl, b_end_excl)
    return max(0, (end - start).days)