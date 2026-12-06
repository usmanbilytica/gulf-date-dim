# gulf-date-dim

**A date dimension for Saudi Arabia and the GCC. Hijri dates, the right weekend for every year, Saudi holidays and Ramadan flags, with Arabic labels. One command, ready for your warehouse, dbt or Power BI.**

[![tests](https://github.com/usmanbilytica/gulf-date-dim/actions/workflows/tests.yml/badge.svg)](https://github.com/usmanbilytica/gulf-date-dim/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Calendar](https://img.shields.io/badge/Hijri-Umm%20al--Qura-0f766e)

Every BI team in the Gulf ends up building the same date table by hand, and most get the same things wrong:

- **The weekend moved.** Saudi Arabia's weekend was Thursday–Friday until 28 June 2013 and Friday–Saturday after it. The UAE moved to Saturday–Sunday in 2022. A single "is_weekend" rule silently breaks every year-on-year working-day comparison.
- **Ramadan moves about 11 days earlier every year.** Comparing March with last March tells you nothing in retail, telecom or banking. You need the Hijri calendar in the same table as the Gregorian one.
- **Holidays follow the Hijri calendar and a few rules.** Eid al-Fitr starts the day after 29 Ramadan. National Day moves to Thursday when it falls on a Friday.

Here is what that means in practice. A support ticket opened on Tuesday 17 March 2026 with a 5-working-day SLA is **due on 26 March**, not 24 March, because Eid al-Fitr and the weekend fall in between.

## Quick start

```bash
pip install git+https://github.com/usmanbilytica/gulf-date-dim
gulf-date-dim --start 2020-01-01 --end 2035-12-31 -o dim_date.csv
```

```
date,day_name_en,is_weekend,is_public_holiday,holiday_name,is_working_day,hijri_date
2026-02-17,Tuesday,False,False,,True,1447-08-29
2026-02-18,Wednesday,False,False,,True,1447-09-01      <- 1 Ramadan 1447
2026-02-20,Friday,True,False,,False,1447-09-03
2026-02-22,Sunday,False,True,Founding Day,False,1447-09-05
```

Do not want to install anything? A ready-made table for 2020–2035 is in [`examples/dim_date_sa_2020_2035.csv`](examples/dim_date_sa_2020_2035.csv). Drop it into dbt as a seed or load it straight into Power BI.

### SQL straight into your warehouse

```bash
gulf-date-dim --start 2020-01-01 --end 2035-12-31 --format sql --dialect sqlserver > dim_date.sql
gulf-date-dim --start 2020-01-01 --end 2035-12-31 --format sql --dialect postgres  > dim_date.sql
```

Dialects: `postgres`, `sqlserver` (Arabic columns as `NVARCHAR` with `N'...'` literals), `mysql`, `generic`. There is also `--format jsonl`.

### From Python

```python
from datetime import date
from gulf_date_dim import build, to_pandas

rows = build(date(2026, 1, 1), date(2026, 12, 31), country="SA")
df = to_pandas(date(2020, 1, 1), date(2035, 12, 31))   # needs pandas
df.groupby("hijri_year")["is_working_day"].sum()
```

## Columns

| Group | Columns |
|---|---|
| Keys | `date_key` (YYYYMMDD), `date` |
| Gregorian | `year`, `quarter`, `month`, `month_name_en`, `month_name_ar`, `day`, `day_of_week` (1=Monday), `day_name_en`, `day_name_ar`, `day_of_year`, `iso_year`, `iso_week`, `is_month_end` |
| Fiscal | `fiscal_year`, `fiscal_quarter` (set `--fiscal-start-month`; the fiscal year is named after the year it ends in) |
| Working time | `is_weekend`, `is_public_holiday`, `holiday_name`, `is_working_day` |
| Hijri (Umm al-Qura) | `hijri_date`, `hijri_year`, `hijri_month`, `hijri_day`, `hijri_month_name_en`, `hijri_month_name_ar` |
| Seasons | `is_ramadan`, `ramadan_day`, `is_last_ten_nights`, `is_day_of_arafah`, `is_hajj_days` (8–13 Dhu al-Hijjah) |

## Countries and weekends

| Country | Weekend history |
|---|---|
| Saudi Arabia `SA` | Thu–Fri, then Fri–Sat from 29 Jun 2013 |
| UAE `AE` | Thu–Fri, Fri–Sat from 1 Sep 2006, Sat–Sun from 1 Jan 2022 |
| Kuwait `KW` | Thu–Fri, then Fri–Sat from 1 Sep 2007 |
| Bahrain `BH` | Thu–Fri, then Fri–Sat from 1 Sep 2006 |
| Qatar `QA` | Thu–Fri, then Fri–Sat from 1 Sep 2003 |
| Oman `OM` | Thu–Fri, then Fri–Sat from 1 May 2013 |

Built-in holidays are for Saudi Arabia. For other countries, or for your own company calendar, pass a holidays file (below).

## Saudi holidays

The built-in rules follow the minimums in the Saudi Labor Law executive regulations:

| Holiday | Rule |
|---|---|
| Eid al-Fitr | 4 days, starting the day after 29 Ramadan |
| Eid al-Adha | 4 days, starting on the Day of Arafah (9 Dhu al-Hijjah) |
| Saudi National Day | 23 September (from 2005); Friday moves to Thursday, Saturday to Sunday |
| Founding Day | 22 February (from 2022); same weekend rule |

**Two things to know.** Government and school holidays are usually longer and are announced every year. Also, Eid is set by moon sighting, which can differ from the Umm al-Qura calendar by a day. So treat Eid dates as the plan, and correct them once they are announced:

```csv
date,holiday_name
2026-03-23,Eid al-Fitr (government)
2026-03-19,
```

```bash
gulf-date-dim --start 2026-01-01 --end 2026-12-31 --holidays my_holidays.csv -o dim_date.csv
```

A name adds or renames a holiday; an empty name removes one.

## Example questions

[`examples/queries.sql`](examples/queries.sql) shows how to answer the questions Gulf BI teams get every year:

- Working days per month for targets and SLAs
- Ramadan against Shaban, by Hijri year, instead of misleading Gregorian month comparisons
- Daily sales pattern inside Ramadan and the last ten nights
- SLA due dates that skip weekends and Eid

## How it works

Hijri dates come from [hijridate](https://github.com/dralshehri/hijridate), which implements the official Umm al-Qura calendar of Saudi Arabia (1343–1500 AH, about 1924–2077). Everything else is plain Python with no other dependencies, and every rule above has a test.

## Related

- [gulf-pii-scanner](https://github.com/usmanbilytica/gulf-pii-scanner): find Saudi and UAE personal data in your tables
- [Awesome GCC Data & AI](https://github.com/usmanbilytica/awesome-gcc-data-ai): open data, rules, Arabic models and tools for the Gulf

Corrections from people who know their country's calendar are very welcome. Please open an issue with the source.

MIT License. Built by [Usman Ahmad](https://github.com/usmanbilytica), [Bilytica](https://bilytica.sa).
