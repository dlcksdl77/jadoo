"""VSOP87D 지구 계수표에서 진폭이 작은 항을 버리고 saju_engine/_vsop87d.py 를 만든다.

원본 계수는 IMCCE 의 VSOP87D.ear 와 같은 값이다. 이 저장소에서는 그 표를 그대로 담고 있는
pymeeus 패키지(pymeeus.Earth.VSOP87_L/B/R, 진폭 1e-8 rad 단위)에서 읽는다.
VSOP87D.ear 파일 경로를 인자로 주면 그 파일을 직접 파싱한다.

    pip install pymeeus
    python tools/gen_vsop87.py                 # pymeeus 에서 생성
    python tools/gen_vsop87.py VSOP87D.ear     # 원본 파일에서 생성

생성기는 원본 항 수와 남긴 항 수를 출력한다. 숫자가 맞지 않으면 파서를 의심한다.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# L·B 는 진폭 1e-7 rad(약 0.02초각) 미만인 항을 버린다.
# R(지구-태양 거리, AU)은 광행차 20.49"/R 에만 쓰이므로 1e-5 AU 미만을 버려도
# 황경 오차가 0.001초각보다 작다.
THRESHOLD = {"L": 1e-7, "B": 1e-7, "R": 1e-5}
OUT = Path(__file__).resolve().parent.parent / "saju_engine" / "_vsop87d.py"

HEADER = re.compile(r"VSOP87 VERSION D4\s+EARTH\s+VARIABLE (\d) \(LBR\)\s+\*T\*\*(\d)\s+(\d+) TERMS")


def from_ear(path: Path) -> dict[str, list[list[tuple[float, float, float]]]]:
    series: dict[str, list[list[tuple[float, float, float]]]] = {"L": [], "B": [], "R": []}
    current = None
    expected: dict[tuple[str, int], int] = {}
    for line in path.read_text().splitlines():
        m = HEADER.search(line)
        if m:
            var = "LBR"[int(m.group(1)) - 1]
            power = int(m.group(2))
            while len(series[var]) <= power:
                series[var].append([])
            current = series[var][power]
            expected[(var, power)] = int(m.group(3))
            continue
        parts = line.split()
        # 정수 계수는 음수 부호가 앞 항에 붙어 토큰 수가 달라지므로 뒤에서부터 A, B, C 를 읽는다.
        if current is None or len(parts) < 8 or not parts[0].isdigit():
            continue
        current.append((float(parts[-3]), float(parts[-2]), float(parts[-1])))
    for (var, power), n in expected.items():
        got = len(series[var][power])
        if got != n:
            raise SystemExit(f"{var}{power}: 헤더는 {n}항인데 {got}항만 읽었습니다")
    return series


def from_pymeeus() -> dict[str, list[list[tuple[float, float, float]]]]:
    import pymeeus.Earth as earth

    def conv(table):
        return [[(a * 1e-8, b, c) for a, b, c in block] for block in table]

    return {"L": conv(earth.VSOP87_L), "B": conv(earth.VSOP87_B), "R": conv(earth.VSOP87_R)}


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    series = from_ear(src) if src else from_pymeeus()
    source = src.name if src else "pymeeus.Earth (VSOP87D)"

    kept: dict[str, list[list[tuple[float, float, float]]]] = {}
    total_in = total_out = 0
    report = []
    for var in "LBR":
        kept[var] = []
        for p, block in enumerate(series[var]):
            terms = [t for t in block if abs(t[0]) >= THRESHOLD[var]]
            kept[var].append(terms)
            total_in += len(block)
            total_out += len(terms)
            report.append(f"{var}{p}: {len(block):4d} -> {len(terms):3d}")
    print("\n".join(report))
    print(f"total: {total_in} -> {total_out} terms -> {OUT.relative_to(OUT.parent.parent)}")

    lines = [
        '"""VSOP87D 지구 계수 (자동 생성 파일, 직접 고치지 말 것).',
        "",
        f"생성: tools/gen_vsop87.py, 원본: {source}",
        f"진폭 기준 L·B {THRESHOLD['L']:g} rad, R {THRESHOLD['R']:g} AU 이상만 남김: {total_in} -> {total_out} 항",
        "각 항은 (A, B, C) 이고 값은 A * cos(B + C * t), t 는 J2000.0 기준 율리우스 천년.",
        '"""',
        "",
    ]
    for var in "LBR":
        lines.append(f"{var} = (")
        for terms in kept[var]:
            lines.append("    (")
            for a, b, c in terms:
                lines.append(f"        ({a!r}, {b!r}, {c!r}),")
            lines.append("    ),")
        lines.append(")")
        lines.append("")
    OUT.write_text("\n".join(lines))


if __name__ == "__main__":
    main()
