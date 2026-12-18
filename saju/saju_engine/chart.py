"""전체 결과(Chart)와 JSON 직렬화."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from .luck_cycles import LuckCycles, annual_luck, major_luck_cycles
from .lunar import solar_to_lunar
from .pillars import BirthData, Pillars, compute_pillars
from .solar_terms import KST
from .ten_gods import analyze

SCHEMA_VERSION = "1.0"


@dataclass
class Chart:
    birth: BirthData
    pillars: Pillars
    analysis: dict[str, Any]
    luck: LuckCycles | None
    annual: list[dict[str, Any]]
    generated_at: datetime

    def to_dict(self) -> dict[str, Any]:
        lunar = solar_to_lunar(self.birth.solar_date)
        return {
            "schema_version": SCHEMA_VERSION,
            "generated_at": self.generated_at.astimezone(KST).isoformat(timespec="seconds"),
            "input": asdict(self.birth),
            "meta": {**self.pillars.meta, "birth_lunar_date": {
                "year": lunar.year, "month": lunar.month, "day": lunar.day, "is_leap": lunar.is_leap}},
            "pillars": self.pillars.to_dict(),
            "analysis": self.analysis,
            "luck": self.luck.to_dict() if self.luck else None,
            "annual": self.annual,
        }

    def to_json(self, **kwargs: Any) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kwargs)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Chart":
        """입력만 복원해 다시 계산한다. 결과는 저장할 대상이 아니다."""
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"지원하지 않는 schema_version 입니다: {data.get('schema_version')}")
        meta = data.get("meta", {})
        return calculate_chart(
            BirthData(**data["input"]),
            day_boundary=meta.get("day_boundary", "midnight"),
            use_true_solar_time=meta.get("true_solar_time"),
        )


def calculate_chart(birth: BirthData, *, day_boundary: str = "midnight",
                    use_true_solar_time: bool | None = None, annual_from: int | None = None,
                    annual_count: int = 10) -> Chart:
    pillars = compute_pillars(birth, day_boundary=day_boundary, use_true_solar_time=use_true_solar_time)
    luck = major_luck_cycles(pillars, birth) if birth.gender else None
    return Chart(
        birth=birth,
        pillars=pillars,
        analysis=analyze(pillars),
        luck=luck,
        annual=annual_luck(pillars, birth, from_year=annual_from, count=annual_count),
        generated_at=datetime.now(KST),
    )
