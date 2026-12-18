"""대운·세운·월운."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .constants import STEM_YANG
from .pillars import BirthData, Pillar, Pillars, pillar_of_index
from .solar_terms import KST, next_boundary, previous_boundary, terms_for_year
from .ten_gods import branch_ten_god, ten_god, twelve_stage

DAYS_PER_YEAR = 365.2422
_DAYS_PER_LUCK_YEAR = 3.0  # 3일 = 1년 (삼명통회 논대운)


@dataclass(frozen=True)
class MajorLuck:
    index: int
    pillar: Pillar
    start_age: float  # 출생 시점을 0으로 둔 나이(만 나이 개념)
    end_age: float
    start_date: datetime
    stem_ten_god: str
    branch_ten_god: str
    twelve_stage: str

    @property
    def text(self) -> str:
        return self.pillar.text

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "pillar": self.pillar.text,
            "korean": self.pillar.korean,
            "start_age": round(self.start_age, 2),
            "end_age": round(self.end_age, 2),
            "start_year": self.start_date.year,
            "start_date": self.start_date.date().isoformat(),
            "stem_ten_god": self.stem_ten_god,
            "branch_ten_god": self.branch_ten_god,
            "twelve_stage": self.twelve_stage,
        }


@dataclass(frozen=True)
class LuckCycles:
    direction: str  # 순행 | 역행
    reference_term: str
    reference_term_moment: datetime
    days_to_term: float
    start_age: float
    major: list[MajorLuck] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "direction": self.direction,
            "reference_term": self.reference_term,
            "reference_term_moment": self.reference_term_moment.isoformat(timespec="seconds"),
            "days_to_term": round(self.days_to_term, 2),
            "start_age": round(self.start_age, 2),
            "age_basis": "출생 시점 0세 기준(만 나이). 세는나이는 +1",
            "major": [m.to_dict() for m in self.major],
        }


def _direction(year_stem: int, gender: str) -> str:
    is_yang = STEM_YANG[year_stem]
    forward = (is_yang and gender == "male") or ((not is_yang) and gender == "female")
    return "순행" if forward else "역행"


def major_luck_cycles(pillars: Pillars, birth: BirthData, *, count: int = 10) -> LuckCycles:
    """대운. 기준은 12절(節)만 쓴다. 중기를 쓰면 대운수가 크게 틀어진다."""
    if birth.gender is None:
        raise ValueError("대운 계산에는 성별이 필요합니다")
    moment = datetime.fromisoformat(pillars.meta["moment"])
    direction = _direction(pillars.year.stem, birth.gender)
    if direction == "순행":
        term = next_boundary(moment)
        delta_days = (term.moment - moment).total_seconds() / 86400.0
        step = 1
    else:
        term = previous_boundary(moment)
        delta_days = (moment - term.moment).total_seconds() / 86400.0
        step = -1
    start_age = delta_days / _DAYS_PER_LUCK_YEAR
    start_date = moment + timedelta(days=start_age * DAYS_PER_YEAR)
    dm = pillars.day_master
    base = pillars.month.cycle_index
    major = []
    for i in range(1, count + 1):
        p = pillar_of_index(base + step * i)
        age0 = start_age + (i - 1) * 10
        major.append(MajorLuck(
            index=i, pillar=p, start_age=age0, end_age=age0 + 10,
            start_date=(start_date + timedelta(days=(i - 1) * 10 * DAYS_PER_YEAR)).astimezone(KST),
            stem_ten_god=ten_god(dm, p.stem),
            branch_ten_god=branch_ten_god(dm, p.branch),
            twelve_stage=twelve_stage(dm, p.branch),
        ))
    return LuckCycles(direction, term.name, term.moment, delta_days, start_age, major)


def annual_luck(pillars: Pillars, birth: BirthData, *, from_year: int | None = None,
                count: int = 10) -> list[dict[str, Any]]:
    """세운. 연도 단위(입춘 기준 간지). 연도 중간 경계는 호출하는 쪽에서 절기로 판단한다."""
    start = from_year or birth.solar_date.year
    dm = pillars.day_master
    out = []
    for year in range(start, start + count):
        p = pillar_of_index((year - 1984) % 60)
        out.append({
            "year": year,
            "age": year - birth.solar_date.year,  # 만 나이(그해 생일 이후)
            "pillar": p.text,
            "korean": p.korean,
            "stem_ten_god": ten_god(dm, p.stem),
            "branch_ten_god": branch_ten_god(dm, p.branch),
            "twelve_stage": twelve_stage(dm, p.branch),
        })
    return out


_MONTH_TERMS = ("입춘", "경칩", "청명", "입하", "망종", "소서", "입추", "백로", "한로", "입동", "대설")


def monthly_luck(year: int, day_master: int | None = None) -> list[dict[str, Any]]:
    """year 년(입춘~다음 해 입춘 전) 12개월의 월운. 12번째(축월)는 다음 해 소한에 시작한다."""
    year_stem = pillar_of_index((year - 1984) % 60).stem
    base = ((year_stem % 5) * 2 + 2) % 10
    terms = {t.name: t.moment for t in terms_for_year(year)}
    starts = [terms[n] for n in _MONTH_TERMS] + [{t.name: t.moment for t in terms_for_year(year + 1)}["소한"]]
    names = list(_MONTH_TERMS) + ["소한"]
    out = []
    for i, (name, start) in enumerate(zip(names, starts)):
        p = Pillar(stem=(base + i) % 10, branch=(i + 2) % 12)
        item = {
            "month": f"{i + 1}월(절기 기준)",
            "term": name,
            "start": start.strftime("%Y-%m-%d %H:%M"),
            "pillar": p.text,
            "korean": p.korean,
        }
        if day_master is not None:
            item["stem_ten_god"] = ten_god(day_master, p.stem)
            item["branch_ten_god"] = branch_ten_god(day_master, p.branch)
        out.append(item)
    return out
