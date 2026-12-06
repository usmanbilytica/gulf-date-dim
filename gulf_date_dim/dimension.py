"""Build date dimension rows."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from datetime import date, timedelta

from . import calendar as cal

COLUMNS = [
    "date_key", "date", "year", "quarter", "month", "month_name_en", "month_name_ar",
    "day", "day_of_week", "day_name_en", "day_name_ar", "day_of_year",
    "iso_year", "iso_week", "is_month_end",
    "fiscal_year", "fiscal_quarter",
    "is_weekend", "is_public_holiday", "holiday_name", "is_working_day",
    "hijri_date", "hijri_year", "hijri_month", "hijri_day",
    "hijri_month_name_en", "hijri_month_name_ar",
    "is_ramadan", "ramadan_day", "is_last_ten_nights",
    "is_day_of_arafah", "is_hajj_days",
]


def _fiscal(day: date, start_month: int) -> tuple[int, int]:
    """Fiscal year is named after the calendar year it ends in."""
    shifted = (day.month - start_month) % 12
    fiscal_year = day.year + (1 if start_month > 1 and day.month >= start_month else 0)
    return fiscal_year, shifted // 3 + 1


def build_rows(
    start: date,
    end: date,
    country: str = "SA",
    fiscal_year_start_month: int = 1,
    holiday_overrides: Mapping[date, str | None] | None = None,
) -> Iterator[dict]:
    """Yield one dict per day from start to end inclusive.

    holiday_overrides maps a date to a holiday name, or to None to remove a holiday,
    so you can correct Eid dates after the official announcement.
    Saudi holidays are built in; for other countries pass your own as overrides.
    """
    country = country.upper()
    if country not in cal.COUNTRIES:
        raise ValueError(f"country must be one of {', '.join(cal.COUNTRIES)}")
    if not 1 <= fiscal_year_start_month <= 12:
        raise ValueError("fiscal_year_start_month must be 1-12")
    if end < start:
        raise ValueError("end must not be before start")
    overrides = dict(holiday_overrides or {})

    day = start
    while day <= end:
        h = cal.to_hijri(day)
        if country == "SA":
            holiday = cal.saudi_holidays(day.year).get(day)
        else:
            holiday = None
        if day in overrides:
            holiday = overrides[day]
        weekend = cal.is_weekend(day, country)
        iso = day.isocalendar()
        fy, fq = _fiscal(day, fiscal_year_start_month)
        ramadan = h.month == 9
        yield {
            "date_key": int(day.strftime("%Y%m%d")),
            "date": day.isoformat(),
            "year": day.year,
            "quarter": (day.month - 1) // 3 + 1,
            "month": day.month,
            "month_name_en": cal.MONTH_NAMES_EN[day.month - 1],
            "month_name_ar": cal.MONTH_NAMES_AR[day.month - 1],
            "day": day.day,
            "day_of_week": day.isoweekday(),
            "day_name_en": cal.DAY_NAMES_EN[day.weekday()],
            "day_name_ar": cal.DAY_NAMES_AR[day.weekday()],
            "day_of_year": day.timetuple().tm_yday,
            "iso_year": iso[0],
            "iso_week": iso[1],
            "is_month_end": (day + timedelta(days=1)).month != day.month,
            "fiscal_year": fy,
            "fiscal_quarter": fq,
            "is_weekend": weekend,
            "is_public_holiday": holiday is not None,
            "holiday_name": holiday or "",
            "is_working_day": not weekend and holiday is None,
            "hijri_date": f"{h.year:04d}-{h.month:02d}-{h.day:02d}",
            "hijri_year": h.year,
            "hijri_month": h.month,
            "hijri_day": h.day,
            "hijri_month_name_en": cal.HIJRI_MONTHS_EN[h.month - 1],
            "hijri_month_name_ar": cal.HIJRI_MONTHS_AR[h.month - 1],
            "is_ramadan": ramadan,
            "ramadan_day": h.day if ramadan else None,
            "is_last_ten_nights": ramadan and h.day >= 21,
            "is_day_of_arafah": h.month == 12 and h.day == 9,
            "is_hajj_days": h.month == 12 and 8 <= h.day <= 13,
        }
        day += timedelta(days=1)


def build(start: date, end: date, **kwargs) -> list[dict]:
    return list(build_rows(start, end, **kwargs))


def to_pandas(start: date, end: date, **kwargs):
    """Return a pandas DataFrame (pandas must be installed)."""
    import pandas as pd

    df = pd.DataFrame(build_rows(start, end, **kwargs), columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    df["ramadan_day"] = df["ramadan_day"].astype("Int64")
    return df
