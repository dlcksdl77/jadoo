"""KASI 월력 데이터 기반 음양력 변환 (1900~2050)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache

from ._kasi_lunar import MAX_YEAR, MIN_YEAR, RECORDS

# 1900년 음력 1월 1일 = 양력 1900년 1월 31일
_ANCHOR = date(1900, 1, 31)


@dataclass(frozen=True)
class LunarDate:
    year: int
    month: int
    day: int
    is_leap: bool = False

    def __str__(self) -> str:
        return f"{self.year}년 {'윤' if self.is_leap else ''}{self.month}월 {self.day}일"


def _record(year: int) -> int:
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"음력 변환은 {MIN_YEAR}~{MAX_YEAR}년만 지원합니다")
    return RECORDS[year - MIN_YEAR]


def leap_month(year: int) -> int:
    """그 해의 윤달 번호. 없으면 0."""
    return (_record(year) >> 12) & 0x0F


def month_length(year: int, month: int, is_leap: bool = False) -> int:
    """음력 (연, 월)의 일수. 1월이 비트 11, 12월이 비트 0 이다."""
    if not 1 <= month <= 12:
        raise ValueError("음력 월은 1~12 입니다")
    rec = _record(year)
    if is_leap:
        if leap_month(year) != month:
            raise ValueError(f"{year}년에는 윤{month}월이 없습니다")
        return 30 if (rec >> 16) & 0x01 else 29
    return 30 if (rec >> (12 - month)) & 0x01 else 29


def lunar_year_days(year: int) -> int:
    return (_record(year) >> 17) & 0x1FF


def _months(year: int) -> list[tuple[int, bool]]:
    leap = leap_month(year)
    out = []
    for month in range(1, 13):
        out.append((month, False))
        if month == leap:
            out.append((month, True))
    return out


@lru_cache(maxsize=1)
def _year_starts() -> dict[int, date]:
    """음력 연도별 1월 1일의 양력 날짜."""
    starts = {}
    current = _ANCHOR
    for year in range(MIN_YEAR, MAX_YEAR + 1):
        starts[year] = current
        current = current + timedelta(days=lunar_year_days(year))
    return starts


def solar_to_lunar(solar: date) -> LunarDate:
    starts = _year_starts()
    if solar < _ANCHOR or solar.year > MAX_YEAR:
        raise ValueError("음력 변환 범위를 벗어났습니다")
    year = solar.year if solar >= starts[solar.year] else solar.year - 1
    remaining = (solar - starts[year]).days
    for month, is_leap in _months(year):
        length = month_length(year, month, is_leap)
        if remaining < length:
            return LunarDate(year, month, remaining + 1, is_leap)
        remaining -= length
    raise ValueError("음력 변환 범위를 벗어났습니다")


def lunar_to_solar(lunar: LunarDate) -> date:
    if not 1 <= lunar.day <= month_length(lunar.year, lunar.month, lunar.is_leap):
        raise ValueError(f"{lunar} 은 없는 날짜입니다")
    offset = 0
    for month, is_leap in _months(lunar.year):
        if (month, is_leap) == (lunar.month, lunar.is_leap):
            return _year_starts()[lunar.year] + timedelta(days=offset + lunar.day - 1)
        offset += month_length(lunar.year, month, is_leap)
    raise AssertionError("음력 변환 중 오류")
