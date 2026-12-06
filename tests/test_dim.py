import csv
import io
import sqlite3
from datetime import date

import pytest

from gulf_date_dim import COLUMNS, build, is_weekend, saudi_holidays
from gulf_date_dim.cli import main
from gulf_date_dim.writers import write_csv, write_sql


def row(d, **kw):
    return build(d, d, **kw)[0]


def test_columns_match():
    assert list(row(date(2026, 1, 1)).keys()) == COLUMNS


@pytest.mark.parametrize("d, hijri", [
    (date(2025, 3, 1), "1446-09-01"),   # Ramadan 1446 began
    (date(2025, 3, 30), "1446-10-01"),  # Eid al-Fitr 1446
    (date(2024, 6, 16), "1445-12-10"),  # Eid al-Adha 1445
    (date(2026, 2, 18), "1447-09-01"),  # Ramadan 1447
])
def test_hijri_dates(d, hijri):
    assert row(d)["hijri_date"] == hijri


def test_saudi_weekend_change_2013():
    assert is_weekend(date(2013, 6, 27), "SA")       # Thursday, old weekend
    assert not is_weekend(date(2013, 6, 29 - 7), "SA")  # Saturday under old rule
    assert is_weekend(date(2013, 6, 29), "SA")       # first Saturday weekend
    assert not is_weekend(date(2013, 7, 4), "SA")    # Thursday now a working day


def test_uae_weekend_2022():
    assert is_weekend(date(2021, 12, 31), "AE")      # Friday
    assert not is_weekend(date(2022, 1, 7), "AE")    # Friday after the change
    assert is_weekend(date(2022, 1, 9), "AE")        # Sunday


def test_eid_al_fitr_1446():
    h = saudi_holidays(2025)
    # Ramadan 1446 had 29 days: 29 Ramadan = 2025-03-29, so the holiday is 30 Mar - 2 Apr
    for d in ["2025-03-30", "2025-03-31", "2025-04-01", "2025-04-02"]:
        assert h[date.fromisoformat(d)] == "Eid al-Fitr"
    assert date(2025, 3, 29) not in h
    assert date(2025, 4, 3) not in h


def test_eid_al_adha_starts_on_arafah():
    h = saudi_holidays(2024)
    assert h[date(2024, 6, 15)] == "Eid al-Adha"   # 9 Dhu al-Hijjah 1445
    assert h[date(2024, 6, 18)] == "Eid al-Adha"
    assert date(2024, 6, 19) not in h
    assert row(date(2024, 6, 15))["is_day_of_arafah"]


def test_fixed_holidays_move_off_weekend():
    assert saudi_holidays(2025)[date(2025, 2, 23)] == "Founding Day"     # 22 Feb was a Saturday
    assert saudi_holidays(2026)[date(2026, 9, 23)] == "Saudi National Day"  # Wednesday, unchanged
    assert saudi_holidays(2022)[date(2022, 9, 22)] == "Saudi National Day"  # 23 Sep 2022 was a Friday
    assert all(n != "Founding Day" for n in saudi_holidays(2021).values())


def test_working_day_and_ramadan_flags():
    r = row(date(2025, 3, 25))
    assert r["is_ramadan"] and r["ramadan_day"] == 25 and r["is_last_ten_nights"]
    assert r["is_working_day"]
    assert not row(date(2025, 3, 30))["is_working_day"]


def test_overrides_and_other_countries():
    r = row(date(2025, 12, 2), country="AE", holiday_overrides={date(2025, 12, 2): "UAE National Day"})
    assert r["holiday_name"] == "UAE National Day" and not r["is_working_day"]
    r = row(date(2025, 3, 30), holiday_overrides={date(2025, 3, 30): None})
    assert not r["is_public_holiday"]


def test_fiscal_year():
    r = row(date(2025, 7, 1), fiscal_year_start_month=7)
    assert (r["fiscal_year"], r["fiscal_quarter"]) == (2026, 1)
    r = row(date(2025, 6, 30), fiscal_year_start_month=7)
    assert (r["fiscal_year"], r["fiscal_quarter"]) == (2025, 4)


def test_csv_roundtrip_arabic():
    buf = io.StringIO()
    assert write_csv(build(date(2026, 1, 1), date(2026, 1, 31)), buf) == 31
    rows = list(csv.DictReader(io.StringIO(buf.getvalue())))
    assert rows[0]["day_name_ar"] == "الخميس"


def test_sql_loads_into_sqlite():
    buf = io.StringIO()
    write_sql(build(date(2024, 1, 1), date(2025, 12, 31)), buf, dialect="generic", batch_size=200)
    con = sqlite3.connect(":memory:")
    con.executescript(buf.getvalue())
    assert con.execute("select count(*) from dim_date").fetchone()[0] == 731
    assert con.execute("select count(*) from dim_date where is_ramadan").fetchone()[0] in (59, 60)


def test_cli(tmp_path):
    out = tmp_path / "d.csv"
    assert main(["--start", "2026-01-01", "--end", "2026-12-31", "-o", str(out)]) == 0
    assert len(out.read_text(encoding="utf-8").splitlines()) == 366
    with pytest.raises(SystemExit):
        main(["--start", "2026-02-01", "--end", "2026-01-01"])
