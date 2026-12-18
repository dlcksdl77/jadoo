"""명령줄 도구.

    python -m saju_engine.cli chart --birth 1990-05-15 --time 14:30 --gender male
    python -m saju_engine.cli chart --birth 1990-04-21 --lunar --gender female --json
    python -m saju_engine.cli terms 2026
"""

from __future__ import annotations

import argparse
import sys

from .chart import calculate_chart
from .constants import ELEMENTS
from .pillars import BirthData
from .solar_terms import terms_for_year


def _fmt(x: float) -> str:
    return f"{x:g}"


def cmd_chart(args: argparse.Namespace) -> int:
    y, m, d = (int(v) for v in args.birth.split("-"))
    hour = minute = None
    if args.time:
        hour, minute = (int(v) for v in args.time.split(":"))
    birth = BirthData(y, m, d, hour, minute or 0, gender=args.gender,
                      calendar="lunar" if args.lunar else "solar", is_leap_month=args.leap,
                      longitude=args.longitude)
    chart = calculate_chart(birth, day_boundary=args.day_boundary)
    if args.json:
        print(chart.to_json(indent=2))
        return 0
    p, a = chart.pillars, chart.analysis
    cols = [p.year, p.month, p.day, p.hour]
    print("사주  " + "  ".join(c.text if c else "??" for c in cols))
    print("      년주  월주  일주  시주")
    dm = a["day_master"]
    yy = a["yin_yang"]
    print(f"일간  {dm['stem']}({dm['element']})  음양 {yy['yang']}:{yy['yin']}")
    print(f"월 구간 {p.meta['month_term']} 절입 이후")
    e = a["elements_with_hidden"]
    print("오행  " + "  ".join(f"{k}{_fmt(e[k])}" for k in ELEMENTS) + "  (지장간 0.5 가중)")
    sinsal = ", ".join(f"{s['name']}({s['position']})" for s in a["sinsal"]) or "없음"
    print(f"신살  {sinsal}")
    g = a["gongmang"]
    print(f"공망  {''.join(g['branches'])}" + (f" ({', '.join(g['positions'])})" if g["positions"] else ""))
    if chart.luck:
        L = chart.luck
        print(f"대운  {L.direction} · 대운수 {L.start_age:.2f} (기준 {L.reference_term}까지 {L.days_to_term:.2f}일)")
        for mj in L.major[: args.luck]:
            print(f"  {mj.start_age:4.1f}세 {mj.text}  {mj.start_date.year}년  {mj.stem_ten_god}/{mj.branch_ten_god}")
    return 0


def cmd_terms(args: argparse.Namespace) -> int:
    for t in terms_for_year(args.year):
        mark = "절" if t.is_boundary else "  "
        print(f"{t.name}({t.hanja}) {t.longitude:5.0f}°  {mark}  {t.moment:%Y-%m-%d %H:%M:%S}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="saju_engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("chart", help="사주 원국·대운 출력")
    c.add_argument("--birth", required=True, help="YYYY-MM-DD")
    c.add_argument("--time", help="HH:MM (모르면 생략)")
    c.add_argument("--gender", choices=["male", "female"])
    c.add_argument("--lunar", action="store_true", help="음력 날짜")
    c.add_argument("--leap", action="store_true", help="음력 윤달")
    c.add_argument("--longitude", type=float, help="출생지 경도(주면 진태양시 보정)")
    c.add_argument("--day-boundary", choices=["midnight", "23h"], default="midnight")
    c.add_argument("--luck", type=int, default=3, help="표시할 대운 개수")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_chart)
    t = sub.add_parser("terms", help="24절기 절입 시각")
    t.add_argument("year", type=int)
    t.set_defaults(func=cmd_terms)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
