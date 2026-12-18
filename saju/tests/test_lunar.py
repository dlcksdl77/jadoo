from datetime import date, timedelta

import pytest

from saju_engine.lunar import LunarDate, leap_month, lunar_to_solar, solar_to_lunar


def test_round_trip_1900_2050():
    d = date(1900, 2, 1)
    end = date(2050, 12, 31)
    n = 0
    while d <= end:
        assert lunar_to_solar(solar_to_lunar(d)) == d
        d += timedelta(days=1)
        n += 1
    assert n == 55_121


def test_kasi_anchors():
    assert lunar_to_solar(LunarDate(2026, 1, 1)) == date(2026, 2, 17)
    assert solar_to_lunar(date(2027, 1, 8)) == LunarDate(2026, 12, 1)
    assert lunar_to_solar(LunarDate(1990, 4, 21)) == date(1990, 5, 15)
    assert lunar_to_solar(LunarDate(1990, 5, 1, True)) == date(1990, 6, 23)


def test_leap_months():
    assert leap_month(2025) == 6
    assert leap_month(2026) == 0
    with pytest.raises(ValueError):
        lunar_to_solar(LunarDate(2026, 6, 1, True))


def test_matches_korean_lunar_calendar_package():
    klc = pytest.importorskip("korean_lunar_calendar")
    cal = klc.KoreanLunarCalendar()
    d = date(1900, 3, 1)
    while d <= date(2050, 12, 1):
        cal.setSolarDate(d.year, d.month, d.day)
        ours = solar_to_lunar(d)
        assert (ours.year, ours.month, ours.day, ours.is_leap) == (
            cal.lunarYear, cal.lunarMonth, cal.lunarDay, cal.isIntercalation), d
        d += timedelta(days=97)
