"""입력 정규화와 사주 네 기둥."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .constants import BRANCH_ELEMENT, BRANCHES, BRANCHES_KO, STEM_ELEMENT, STEMS, STEMS_KO
from .lunar import LunarDate, lunar_to_solar
from .solar_terms import KST, month_branch_index, next_term, previous_boundary, previous_term, terms_for_year

STANDARD_LONGITUDE = 135.0  # 한국 표준시(UTC+9)의 기준 경도
SEOUL_LONGITUDE = 126.98


def historic_utc_offset_minutes(d: date) -> int:
    """한국 표준시의 역사적 UTC 오프셋(분).

    확실한 구간만 반영한다: 1908~1911·1954~1961년 UTC+8:30, 1987·1988년 서머타임.
    1948~1960년 서머타임은 해마다 시행 기간이 달라 자료마다 어긋나므로 넣지 않았다.
    """
    if date(1908, 4, 1) <= d <= date(1911, 12, 31):
        return 8 * 60 + 30
    if date(1954, 3, 21) <= d <= date(1961, 8, 9):
        return 8 * 60 + 30
    if date(1987, 5, 10) <= d <= date(1987, 10, 11):
        return 10 * 60
    if date(1988, 5, 8) <= d <= date(1988, 10, 9):
        return 10 * 60
    return 9 * 60


@dataclass(frozen=True)
class BirthData:
    year: int
    month: int
    day: int
    hour: int | None = None  # None 이면 시각을 모름
    minute: int = 0
    gender: str | None = None  # "male" | "female"
    calendar: str = "solar"  # "solar" | "lunar"
    is_leap_month: bool = False
    longitude: float | None = None  # 주면 진태양시(경도) 보정을 자동 적용
    historic_offset: bool = True  # 옛 표준시·서머타임 반영 여부

    def __post_init__(self) -> None:
        if self.gender not in (None, "male", "female"):
            raise ValueError("gender 는 'male' 또는 'female' 입니다")
        if self.calendar not in ("solar", "lunar"):
            raise ValueError("calendar 는 'solar' 또는 'lunar' 입니다")
        if self.hour is not None and not (0 <= self.hour <= 23 and 0 <= self.minute <= 59):
            raise ValueError("시각이 올바르지 않습니다")

    @property
    def time_known(self) -> bool:
        return self.hour is not None

    @property
    def solar_date(self) -> date:
        if self.calendar == "lunar":
            return lunar_to_solar(LunarDate(self.year, self.month, self.day, self.is_leap_month))
        return date(self.year, self.month, self.day)

    def utc_offset_minutes(self) -> int:
        return historic_utc_offset_minutes(self.solar_date) if self.historic_offset else 9 * 60

    def to_datetime(self) -> datetime:
        """출생 순간. 시각을 모르면 정오로 둔다(년·월주 판정용, 시주는 만들지 않음)."""
        d = self.solar_date
        hour = self.hour if self.time_known else 12
        minute = self.minute if self.time_known else 0
        tz = timezone(timedelta(minutes=self.utc_offset_minutes()))
        return datetime(d.year, d.month, d.day, hour, minute, tzinfo=tz)


@dataclass(frozen=True)
class Pillar:
    stem: int  # 0=甲 … 9=癸
    branch: int  # 0=子 … 11=亥

    @property
    def gan(self) -> str:
        return STEMS[self.stem]

    @property
    def ji(self) -> str:
        return BRANCHES[self.branch]

    @property
    def text(self) -> str:
        return self.gan + self.ji

    @property
    def korean(self) -> str:
        return STEMS_KO[self.stem] + BRANCHES_KO[self.branch]

    @property
    def cycle_index(self) -> int:
        """60갑자 순번 (甲子=0)."""
        return (6 * self.stem - 5 * self.branch) % 60

    @property
    def stem_element(self) -> str:
        return STEM_ELEMENT[self.stem]

    @property
    def branch_element(self) -> str:
        return BRANCH_ELEMENT[self.branch]

    def to_dict(self) -> dict[str, str]:
        return {"stem": self.gan, "branch": self.ji}


def pillar_of_index(index: int) -> Pillar:
    index %= 60
    return Pillar(stem=index % 10, branch=index % 12)


def _jdn(d: date) -> int:
    return d.toordinal() + 1721425


# 2026-02-17 은 임술(壬戌, 60갑자 58번)일이다. KASI 달력자료 일진 표와 맞춘 값이며
# tests 에서 다른 날짜들로 교차 검증한다.
DAY_CYCLE_OFFSET = 49


def day_cycle_index(d: date) -> int:
    return (_jdn(d) + DAY_CYCLE_OFFSET) % 60


def year_pillar(moment: datetime) -> tuple[Pillar, int]:
    """입춘 기준 년주와 사주년. 1984년이 甲子년."""
    m = moment.astimezone(KST)
    ipchun = None
    for y in (m.year - 1, m.year, m.year + 1):
        for term in terms_for_year(y):
            if term.name == "입춘" and term.moment <= moment:
                ipchun = term
    if ipchun is None:
        raise RuntimeError("입춘 절입을 찾지 못했습니다")
    saju_year = ipchun.year
    return pillar_of_index((saju_year - 1984) % 60), saju_year


def month_pillar(moment: datetime, year_stem: int) -> Pillar:
    """절기 기준 월주. 월간은 오호둔법(甲己년 丙寅월 시작)."""
    branch_idx = month_branch_index(moment)  # 0=寅
    base = ((year_stem % 5) * 2 + 2) % 10
    return Pillar(stem=(base + branch_idx) % 10, branch=(branch_idx + 2) % 12)


def hour_pillar(local: datetime, day_stem: int) -> Pillar:
    """시주. 23:00~00:59 는 子시. 시간은 오서둔법(甲己일 甲子시 시작)."""
    branch = ((local.hour + 1) // 2) % 12
    base = ((day_stem % 5) * 2) % 10
    return Pillar(stem=(base + branch) % 10, branch=branch)


def true_solar_time(moment: datetime, longitude: float) -> datetime:
    """경도 보정한 지방평균태양시(벽시계 값, tzinfo 없음). 경도 1도 = 4분."""
    utc = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return utc + timedelta(minutes=longitude * 4.0)


@dataclass(frozen=True)
class Pillars:
    year: Pillar
    month: Pillar
    day: Pillar
    hour: Pillar | None
    meta: dict[str, Any] = field(default_factory=dict, compare=False)

    @property
    def all(self) -> list[Pillar]:
        return [p for p in (self.year, self.month, self.day, self.hour) if p is not None]

    @property
    def positioned(self) -> list[tuple[int, Pillar]]:
        return [(i, p) for i, p in enumerate((self.year, self.month, self.day, self.hour)) if p is not None]

    @property
    def day_master(self) -> int:
        return self.day.stem

    def __str__(self) -> str:
        return "  ".join(p.text if p else "??" for p in (self.year, self.month, self.day, self.hour))

    def to_dict(self) -> dict[str, Any]:
        return {
            "year": self.year.to_dict(),
            "month": self.month.to_dict(),
            "day": self.day.to_dict(),
            "hour": self.hour.to_dict() if self.hour is not None else None,
            "day_master": STEMS[self.day_master],
        }


def compute_pillars(birth: BirthData, *, day_boundary: str = "midnight",
                    use_true_solar_time: bool | None = None) -> Pillars:
    """네 기둥을 계산한다.

    - 년주·월주는 출생 순간(절대 시각)과 절입 시각을 비교한다.
    - 일주·시주는 벽시계 시각으로 정한다. 진태양시 보정을 쓰면 경도로 보정한 지방시를 쓴다.
      (use_true_solar_time=None 이면 경도가 입력됐을 때만 보정)
    - day_boundary: "midnight"(기본, 자정에 일주 변경) 또는 "23h"(23시에 다음 날로).
    """
    if day_boundary not in ("midnight", "23h"):
        raise ValueError("day_boundary 는 'midnight' 또는 '23h' 입니다")
    moment = birth.to_datetime()
    applied = birth.longitude is not None if use_true_solar_time is None else use_true_solar_time
    longitude = birth.longitude if birth.longitude is not None else SEOUL_LONGITUDE

    y_pillar, saju_year = year_pillar(moment)
    m_pillar = month_pillar(moment, y_pillar.stem)

    local = true_solar_time(moment, longitude) if applied else moment.replace(tzinfo=None)
    day_date = local.date()
    if day_boundary == "23h" and local.hour >= 23:
        day_date += timedelta(days=1)
    d_pillar = pillar_of_index(day_cycle_index(day_date))
    h_pillar = hour_pillar(local, d_pillar.stem) if birth.time_known else None

    meta = {
        "saju_year": saju_year,
        "month_term": previous_boundary(moment).name,
        "previous_term": previous_term(moment).name,
        "next_term": next_term(moment).name,
        "moment": moment.isoformat(timespec="minutes"),
        "time_known": birth.time_known,
        "true_solar_time": applied,
        "longitude": longitude if applied else None,
        "local_time": local.isoformat(timespec="minutes") if birth.time_known else None,
        "day_boundary": day_boundary,
        "birth_solar_date": birth.solar_date.isoformat(),
    }
    return Pillars(y_pillar, m_pillar, d_pillar, h_pillar, meta)
