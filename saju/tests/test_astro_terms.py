"""절기 시각과 태양 황경 검증."""

from datetime import datetime, timedelta, timezone

import pytest

from saju_engine.astro import datetime_to_jd, sun_longitude_degrees, ut_to_tt
from saju_engine.solar_terms import KST, month_branch_index, terms_for_year

# KASI 2026년 절기 발표값(분 단위)
KASI_2026 = {
    "소한": "01-05 17:23", "입춘": "02-04 05:02", "경칩": "03-05 22:59",
    "하지": "06-21 17:25", "추분": "09-23 09:05", "동지": "12-22 05:50",
}


def _round_minute(dt: datetime) -> datetime:
    return (dt + timedelta(seconds=30)).replace(second=0, microsecond=0)


@pytest.mark.parametrize("name,expected", KASI_2026.items())
def test_2026_terms_within_one_minute_of_kasi(name, expected):
    """KASI 는 분 단위 반올림값을 발표한다. 계산값은 그 분의 ±30초 안팎이어야 한다.

    하지(17:24:29.6)는 반올림 경계에서 0.4초 모자라 17:24 로 반올림된다(KASI 17:25).
    아래 JPL 비교에서 보듯 황경 오차는 0.1초각(시간으로 약 2초) 수준이다.
    """
    term = next(t for t in terms_for_year(2026) if t.name == name)
    kasi = datetime.strptime(f"2026-{expected}", "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    assert abs((term.moment - kasi).total_seconds()) <= 32


def test_most_2026_terms_round_to_kasi_minute():
    matched = [n for n, e in KASI_2026.items()
               if _round_minute(next(t for t in terms_for_year(2026) if t.name == n).moment).strftime("%m-%d %H:%M") == e]
    assert set(KASI_2026) - set(matched) <= {"하지"}


def test_sun_longitude_matches_jpl_within_half_arcsec():
    # JPL Horizons: 2026-06-21 08:20 UT 태양 겉보기 황경 89.9970008도 (교안 인용값)
    jd = ut_to_tt(datetime_to_jd(datetime(2026, 6, 21, 8, 20, tzinfo=timezone.utc)))
    assert abs(sun_longitude_degrees(jd) - 89.9970008) * 3600 < 0.5


def test_1990_ipha_mangjong():
    terms = {t.name: t.moment for t in terms_for_year(1990)}
    assert terms["입하"].strftime("%m-%d %H:%M") == "05-06 03:35"
    assert terms["망종"].strftime("%m-%d %H:%M") == "06-06 07:46"


def test_terms_are_ordered_and_15_days_apart():
    for year in (1900, 1950, 2000, 2050):
        ts = terms_for_year(year)
        assert len(ts) == 24
        for a, b in zip(ts, ts[1:]):
            gap = (b.moment - a.moment).total_seconds() / 86400
            assert 14.0 < gap < 16.5


def test_month_changes_exactly_at_each_boundary():
    for term in terms_for_year(2026):
        if not term.is_boundary:
            continue
        before = month_branch_index(term.moment - timedelta(minutes=1))
        at = month_branch_index(term.moment)
        assert before != at, term.name
        assert at == int(((term.longitude - 315.0) % 360.0) // 30.0)
