"""한국천문연구원(KASI) 월력 데이터로 saju_engine/_kasi_lunar.py 를 만든다.

데이터 원본은 korean_lunar_calendar 패키지(MIT)의 KOREAN_LUNAR_DATA 로,
KASI 음양력 자료를 연도마다 32비트 정수 하나로 담은 표다.

    비트 0~11  1월~12월의 대소 (1월이 비트 11, 12월이 비트 0. 1이면 30일)
    비트 12~15 윤달 번호 (0이면 없음)
    비트 16    윤달의 대소
    비트 17~25 그 해 음력 총 일수

생성할 때 비트로 센 일수와 비트 17~25 의 총 일수가 맞는지 검사한다.

    pip install korean_lunar_calendar
    python tools/gen_kasi_lunar.py
"""

from __future__ import annotations

from pathlib import Path

from korean_lunar_calendar import KoreanLunarCalendar

MIN_YEAR, MAX_YEAR = 1900, 2050
OUT = Path(__file__).resolve().parent.parent / "saju_engine" / "_kasi_lunar.py"


def year_days(rec: int) -> int:
    days = sum(30 if (rec >> (12 - m)) & 1 else 29 for m in range(1, 13))
    if (rec >> 12) & 0xF:
        days += 30 if (rec >> 16) & 1 else 29
    return days


def main() -> None:
    data = KoreanLunarCalendar.KOREAN_LUNAR_DATA
    base = KoreanLunarCalendar.KOREAN_LUNAR_BASE_YEAR
    records = []
    for year in range(MIN_YEAR, MAX_YEAR + 1):
        rec = data[year - base]
        if year_days(rec) != (rec >> 17) & 0x1FF:
            raise SystemExit(f"{year}: 월 대소 합과 총 일수가 다릅니다")
        records.append(rec)
    lines = [
        '"""KASI 음양력 월력 데이터 (자동 생성 파일, 직접 고치지 말 것).',
        "",
        "생성: tools/gen_kasi_lunar.py, 원본: korean_lunar_calendar.KOREAN_LUNAR_DATA (MIT)",
        '"""',
        "",
        f"MIN_YEAR = {MIN_YEAR}",
        f"MAX_YEAR = {MAX_YEAR}",
        "",
        "RECORDS = (",
    ]
    for i in range(0, len(records), 6):
        chunk = ", ".join(f"0x{r:08x}" for r in records[i : i + 6])
        lines.append(f"    {chunk},  # {MIN_YEAR + i}")
    lines.append(")")
    lines.append("")
    OUT.write_text("\n".join(lines))
    print(f"{len(records)} years ({MIN_YEAR}~{MAX_YEAR}) -> {OUT.name}")


if __name__ == "__main__":
    main()
