"""Weekend rules, Hijri labels and Saudi holidays for GCC date dimensions."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

from hijridate import Gregorian, Hijri

# Weekday numbers follow Python: Monday=0 ... Sunday=6
THU, FRI, SAT, SUN = 3, 4, 5, 6

# (effective_from, weekend_days). The last entry whose date is <= the day wins.
# Sources: official announcements of each country's weekend change.
WEEKEND_RULES: dict[str, list[tuple[date, frozenset[int]]]] = {
    "SA": [(date.min, frozenset({THU, FRI})), (date(2013, 6, 29), frozenset({FRI, SAT}))],
    "AE": [
        (date.min, frozenset({THU, FRI})),
        (date(2006, 9, 1), frozenset({FRI, SAT})),
        (date(2022, 1, 1), frozenset({SAT, SUN})),
    ],
    "KW": [(date.min, frozenset({THU, FRI})), (date(2007, 9, 1), frozenset({FRI, SAT}))],
    "BH": [(date.min, frozenset({THU, FRI})), (date(2006, 9, 1), frozenset({FRI, SAT}))],
    "QA": [(date.min, frozenset({THU, FRI})), (date(2003, 9, 1), frozenset({FRI, SAT}))],
    "OM": [(date.min, frozenset({THU, FRI})), (date(2013, 5, 1), frozenset({FRI, SAT}))],
}

COUNTRIES = tuple(WEEKEND_RULES)

DAY_NAMES_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_NAMES_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]

MONTH_NAMES_EN = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
# Names used in Saudi Arabia and most of the Gulf
MONTH_NAMES_AR = [
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
]

HIJRI_MONTHS_EN = [
    "Muharram", "Safar", "Rabi al-Awwal", "Rabi al-Thani", "Jumada al-Ula", "Jumada al-Akhirah",
    "Rajab", "Shaban", "Ramadan", "Shawwal", "Dhu al-Qadah", "Dhu al-Hijjah",
]
HIJRI_MONTHS_AR = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
]


def weekend_days(day: date, country: str = "SA") -> frozenset[int]:
    rules = WEEKEND_RULES[country.upper()]
    current = rules[0][1]
    for start, days in rules:
        if day >= start:
            current = days
    return current


def is_weekend(day: date, country: str = "SA") -> bool:
    return day.weekday() in weekend_days(day, country)


def to_hijri(day: date) -> Hijri:
    """Umm al-Qura Hijri date (the official calendar of Saudi Arabia)."""
    return Gregorian(day.year, day.month, day.day).to_hijri()


def hijri_to_date(year: int, month: int, day: int) -> date:
    g = Hijri(year, month, day).to_gregorian()
    return date(g.year, g.month, g.day)


def _observed(day: date) -> date:
    """Saudi rule for fixed-date holidays: Friday moves to Thursday, Saturday to Sunday."""
    if day >= date(2013, 6, 29):
        if day.weekday() == FRI:
            return day - timedelta(days=1)
        if day.weekday() == SAT:
            return day + timedelta(days=1)
    return day


@lru_cache(maxsize=None)
def saudi_holidays(gregorian_year: int) -> dict[date, str]:
    """Saudi public holidays falling in a Gregorian year, keyed by date.

    Follows the minimums in the Saudi Labor Law executive regulations:
    Eid al-Fitr: 4 days from the day after 29 Ramadan.
    Eid al-Adha: 4 days from the Day of Arafah (9 Dhu al-Hijjah).
    Saudi National Day (23 September) and Founding Day (22 February, from 2022),
    moved off the weekend when they fall on Friday or Saturday.

    Government and school holidays are usually longer and are announced each year.
    The Umm al-Qura calendar can differ by a day from the moon sighting, so treat
    Eid dates as planned dates and correct them with overrides once announced.
    """
    holidays: dict[date, str] = {}
    hijri_years = {to_hijri(date(gregorian_year, 1, 1)).year, to_hijri(date(gregorian_year, 12, 31)).year}
    for hy in sorted(hijri_years):
        fitr_start = hijri_to_date(hy, 9, 29) + timedelta(days=1)
        for i in range(4):
            holidays[fitr_start + timedelta(days=i)] = "Eid al-Fitr"
        adha_start = hijri_to_date(hy, 12, 9)
        for i in range(4):
            holidays[adha_start + timedelta(days=i)] = "Eid al-Adha"
    if gregorian_year >= 2005:
        holidays[_observed(date(gregorian_year, 9, 23))] = "Saudi National Day"
    if gregorian_year >= 2022:
        holidays[_observed(date(gregorian_year, 2, 22))] = "Founding Day"
    return {d: n for d, n in holidays.items() if d.year == gregorian_year}
