"""24절기 절입 시각과 사주 월 판정."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from .astro import jd_to_datetime, julian_day, solve_solar_longitude, tt_to_ut

KST = timezone(timedelta(hours=9), "KST")

# (이름, 한자, 황경, 절 여부). 양력 1월부터의 순서.
TERM_TABLE: tuple[tuple[str, str, float, bool], ...] = (
    ("소한", "小寒", 285.0, True),
    ("대한", "大寒", 300.0, False),
    ("입춘", "立春", 315.0, True),
    ("우수", "雨水", 330.0, False),
    ("경칩", "驚蟄", 345.0, True),
    ("춘분", "春分", 0.0, False),
    ("청명", "淸明", 15.0, True),
    ("곡우", "穀雨", 30.0, False),
    ("입하", "立夏", 45.0, True),
    ("소만", "小滿", 60.0, False),
    ("망종", "芒種", 75.0, True),
    ("하지", "夏至", 90.0, False),
    ("소서", "小暑", 105.0, True),
    ("대서", "大暑", 120.0, False),
    ("입추", "立秋", 135.0, True),
    ("처서", "處暑", 150.0, False),
    ("백로", "白露", 165.0, True),
    ("추분", "秋分", 180.0, False),
    ("한로", "寒露", 195.0, True),
    ("상강", "霜降", 210.0, False),
    ("입동", "立冬", 225.0, True),
    ("소설", "小雪", 240.0, False),
    ("대설", "大雪", 255.0, True),
    ("동지", "冬至", 270.0, False),
)

MONTH_BRANCHES = ("寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑")


@dataclass(frozen=True)
class SolarTerm:
    name: str
    hanja: str
    longitude: float
    is_boundary: bool  # 절(節)이면 True: 사주의 달을 연다
    moment: datetime  # KST, 초 단위까지

    @property
    def year(self) -> int:
        return self.moment.year


@lru_cache(maxsize=256)
def terms_for_year(year: int) -> tuple[SolarTerm, ...]:
    """양력 year 년에 드는 24절기 (소한~동지)."""
    out = []
    for i, (name, hanja, lon, boundary) in enumerate(TERM_TABLE):
        # 소한(1월 5일 무렵)부터 15.2일 간격으로 초기값을 잡는다.
        guess = julian_day(year, 1, 5.0) + i * 15.2184
        jde = solve_solar_longitude(lon, year, guess_jde=guess)
        moment = jd_to_datetime(tt_to_ut(jde)).astimezone(KST)
        out.append(SolarTerm(name, hanja, lon, boundary, moment))
    return tuple(out)


def _terms_around(moment: datetime) -> list[SolarTerm]:
    y = moment.astimezone(KST).year
    return [t for yy in (y - 1, y, y + 1) for t in terms_for_year(yy)]


def previous_term(moment: datetime, boundary_only: bool = False) -> SolarTerm:
    """moment 이전(같은 시각 포함)에 마지막으로 든 절기."""
    cands = [t for t in _terms_around(moment) if t.moment <= moment and (t.is_boundary or not boundary_only)]
    return cands[-1]


def next_term(moment: datetime, boundary_only: bool = False) -> SolarTerm:
    """moment 이후(같은 시각 제외)에 처음 드는 절기."""
    cands = [t for t in _terms_around(moment) if t.moment > moment and (t.is_boundary or not boundary_only)]
    return cands[0]


def previous_boundary(moment: datetime) -> SolarTerm:
    return previous_term(moment, boundary_only=True)


def next_boundary(moment: datetime) -> SolarTerm:
    return next_term(moment, boundary_only=True)


def month_branch_index(moment: datetime) -> int:
    """moment 가 속한 사주 월의 지지 인덱스 (0=寅 … 11=丑). 절입 시각 정각은 새 달."""
    boundary = previous_boundary(moment)
    return int(((boundary.longitude - 315.0) % 360.0) // 30.0)
