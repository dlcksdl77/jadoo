from datetime import date

import pytest

from saju_engine import BirthData, compute_pillars
from saju_engine.pillars import day_cycle_index, historic_utc_offset_minutes, pillar_of_index

KASI_ILJIN = {
    (2026, 2, 17): "壬戌", (2026, 3, 19): "壬辰", (2026, 4, 17): "辛酉",
    (2026, 5, 17): "辛卯", (2026, 6, 15): "庚申", (2026, 12, 22): "庚午",
    (2027, 1, 8): "丁亥",
}


@pytest.mark.parametrize("ymd,expected", KASI_ILJIN.items())
def test_day_cycle_matches_kasi(ymd, expected):
    assert pillar_of_index(day_cycle_index(date(*ymd))).text == expected


def test_reference_chart():
    p = compute_pillars(BirthData(1990, 5, 15, 14, 30, gender="male"))
    assert str(p) == "庚午  辛巳  庚辰  癸未"
    assert p.meta["month_term"] == "입하"


def test_year_changes_at_ipchun_not_new_year():
    assert compute_pillars(BirthData(2026, 2, 4, 4, 50)).year.text == "乙巳"
    assert compute_pillars(BirthData(2026, 2, 4, 5, 10)).year.text == "丙午"
    assert compute_pillars(BirthData(2026, 1, 15, 12, 0)).year.text == "乙巳"
    before = compute_pillars(BirthData(2026, 2, 4, 5, 1))
    after = compute_pillars(BirthData(2026, 2, 4, 5, 3))
    assert (before.month.ji, after.month.ji) == ("丑", "寅")


def test_time_unknown_has_no_hour_pillar():
    p = compute_pillars(BirthData(1985, 8, 20, gender="female"))
    assert p.hour is None
    assert len(p.all) == 3


def test_day_boundary_option():
    b = BirthData(2024, 3, 10, 23, 30)
    mid = compute_pillars(b)
    h23 = compute_pillars(b, day_boundary="23h")
    assert h23.day.cycle_index == (mid.day.cycle_index + 1) % 60
    assert mid.hour.ji == h23.hour.ji == "子"
    with pytest.raises(ValueError):
        compute_pillars(b, day_boundary="noon")


def test_true_solar_time_only_when_longitude_given():
    plain = compute_pillars(BirthData(2010, 10, 10, 13, 20))
    seoul = compute_pillars(BirthData(2010, 10, 10, 13, 20, longitude=126.98))
    assert plain.hour.ji == "未"  # 13:20
    assert seoul.hour.ji == "午"  # 12:48
    assert seoul.meta["true_solar_time"] is True
    assert plain.meta["true_solar_time"] is False


def test_historic_offsets():
    assert historic_utc_offset_minutes(date(1957, 1, 1)) == 510
    assert historic_utc_offset_minutes(date(1988, 7, 1)) == 600
    assert historic_utc_offset_minutes(date(1990, 7, 1)) == 540
    assert BirthData(1988, 7, 1, 10, 0).to_datetime().isoformat() == "1988-07-01T10:00:00+10:00"


def test_lunar_input():
    assert BirthData(1990, 4, 21, calendar="lunar").solar_date == date(1990, 5, 15)
    assert BirthData(1990, 5, 1, calendar="lunar", is_leap_month=True).solar_date == date(1990, 6, 23)
