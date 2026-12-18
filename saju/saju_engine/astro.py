"""천문 계산: 율리우스일, ΔT, 장동, 태양 겉보기 황경, 황경 역산."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from . import _vsop87d

J2000 = 2451545.0
_DEG = math.pi / 180.0
_UNIX_EPOCH_JD = 2440587.5


def julian_day(year: int, month: int, day: float) -> float:
    """그레고리력 날짜(소수 일 포함)의 율리우스일 (Meeus 7.1)."""
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5


def datetime_to_jd(moment: datetime) -> float:
    """시간대가 있는 datetime → 율리우스일(UT)."""
    if moment.tzinfo is None:
        raise ValueError("시간대가 없는 datetime 은 받지 않습니다")
    return moment.timestamp() / 86400.0 + _UNIX_EPOCH_JD


def jd_to_datetime(jd: float) -> datetime:
    """율리우스일(UT) → UTC datetime."""
    return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(days=jd - _UNIX_EPOCH_JD)


# IERS 실측 ΔT(초), 각 해 1월 1일 무렵 값.
_DELTA_T_OBSERVED = {
    1970: 40.18, 1971: 41.17, 1972: 42.23, 1973: 43.37, 1974: 44.49,
    1975: 45.48, 1976: 46.46, 1977: 47.52, 1978: 48.53, 1979: 49.59,
    1980: 50.54, 1981: 51.38, 1982: 52.17, 1983: 52.96, 1984: 53.79,
    1985: 54.34, 1986: 54.87, 1987: 55.32, 1988: 55.82, 1989: 56.30,
    1990: 56.86, 1991: 57.57, 1992: 58.31, 1993: 59.12, 1994: 59.98,
    1995: 60.78, 1996: 61.63, 1997: 62.29, 1998: 62.97, 1999: 63.47,
    2000: 63.83, 2001: 64.09, 2002: 64.30, 2003: 64.47, 2004: 64.57,
    2005: 64.69, 2006: 64.85, 2007: 65.15, 2008: 65.46, 2009: 65.78,
    2010: 66.07, 2011: 66.32, 2012: 66.60, 2013: 66.91, 2014: 67.28,
    2015: 67.64, 2016: 68.10, 2017: 68.59, 2018: 68.97, 2019: 69.22,
    2020: 69.36, 2021: 69.37, 2022: 69.29, 2023: 69.20, 2024: 69.18,
    2025: 69.14, 2026: 69.10,
}


def _espenak_meeus_2005_2050(y: float) -> float:
    t = y - 2000.0
    return 62.92 + 0.32217 * t + 0.005589 * t * t


def delta_t_seconds(year: float) -> float:
    """ΔT = TT - UT (초). 1970~2026 은 실측, 그 밖은 Espenak–Meeus 구간 다항식."""
    y = year
    if 1970.0 <= y <= 2026.0:
        y0 = int(math.floor(y))
        y1 = min(y0 + 1, 2026)
        frac = y - y0
        return _DELTA_T_OBSERVED[y0] * (1 - frac) + _DELTA_T_OBSERVED[y1] * frac
    if y < 1860.0:
        u = (y - 1820.0) / 100.0
        return -20.0 + 32.0 * u * u
    if y < 1900.0:
        t = y - 1860.0
        return 7.62 + 0.5737 * t - 0.251754 * t**2 + 0.01680668 * t**3 - 0.0004473624 * t**4 + t**5 / 233174.0
    if y < 1920.0:
        t = y - 1900.0
        return -2.79 + 1.494119 * t - 0.0598939 * t**2 + 0.0061966 * t**3 - 0.000197 * t**4
    if y < 1941.0:
        t = y - 1920.0
        return 21.20 + 0.84493 * t - 0.076100 * t**2 + 0.0020936 * t**3
    if y < 1961.0:
        t = y - 1950.0
        return 29.07 + 0.407 * t - t**2 / 233.0 + t**3 / 2547.0
    if y < 1970.0:
        t = y - 1975.0
        return 45.45 + 1.067 * t - t**2 / 260.0 - t**3 / 718.0
    # 2026년 이후: 다항식은 최근 ΔT 를 5초가량 크게 예측하므로,
    # 2026년 실측값에서 이어지도록 차이만큼 내려서 쓴다.
    if y <= 2050.0:
        return _espenak_meeus_2005_2050(y) - (_espenak_meeus_2005_2050(2026.0) - _DELTA_T_OBSERVED[2026])
    u = (y - 1820.0) / 100.0
    return -20.0 + 32.0 * u * u - 0.5628 * (2150.0 - y)


# IAU 1980 장동 급수 중 Δψ 진폭 0.005초각 이상인 항 (Meeus 표 22.A).
# (D, M, M', F, Ω, 계수[0.0001"], T 계수)
_NUTATION_TERMS = (
    (0, 0, 0, 0, 1, -171996, -174.2),
    (-2, 0, 0, 2, 2, -13187, -1.6),
    (0, 0, 0, 2, 2, -2274, -0.2),
    (0, 0, 0, 0, 2, 2062, 0.2),
    (0, 1, 0, 0, 0, 1426, -3.4),
    (0, 0, 1, 0, 0, 712, 0.1),
    (-2, 1, 0, 2, 2, -517, 1.2),
    (0, 0, 0, 2, 1, -386, -0.4),
    (0, 0, 1, 2, 2, -301, 0.0),
    (-2, -1, 0, 2, 2, 217, -0.5),
    (-2, 0, 1, 0, 0, -158, 0.0),
    (-2, 0, 0, 2, 1, 129, 0.1),
    (0, 0, -1, 2, 2, 123, 0.0),
    (2, 0, 0, 0, 0, 63, 0.0),
    (0, 0, 1, 0, 1, 63, 0.1),
    (2, 0, -1, 2, 2, -59, 0.0),
    (0, 0, -1, 0, 1, -58, -0.1),
    (0, 0, 1, 2, 1, -51, 0.0),
)


def nutation_longitude_arcsec(jde: float) -> float:
    """황경 장동 Δψ (초각)."""
    t = (jde - J2000) / 36525.0
    d = 297.85036 + 445267.111480 * t - 0.0019142 * t * t + t**3 / 189474.0
    m = 357.52772 + 35999.050340 * t - 0.0001603 * t * t - t**3 / 300000.0
    mp = 134.96298 + 477198.867398 * t + 0.0086972 * t * t + t**3 / 56250.0
    f = 93.27191 + 483202.017538 * t - 0.0036825 * t * t + t**3 / 327270.0
    om = 125.04452 - 1934.136261 * t + 0.0020708 * t * t + t**3 / 450000.0
    total = 0.0
    for cd, cm, cmp_, cf, co, coef, tcoef in _NUTATION_TERMS:
        arg = (cd * d + cm * m + cmp_ * mp + cf * f + co * om) * _DEG
        total += (coef + tcoef * t) * math.sin(arg)
    return total * 1e-4


def _vsop87_sum(var: str, t: float) -> float:
    series = getattr(_vsop87d, var)
    value = 0.0
    tp = 1.0
    for block in series:
        value += tp * sum(a * math.cos(b + c * t) for a, b, c in block)
        tp *= t
    return value


def sun_longitude_degrees(jde: float) -> float:
    """태양의 지심 겉보기 황경(도). FK5 보정 + 장동 + 광행차 반영. jde 는 TT 기준."""
    t = (jde - J2000) / 365250.0
    earth_l = _vsop87_sum("L", t)
    earth_b = _vsop87_sum("B", t)
    earth_r = _vsop87_sum("R", t)
    theta = math.degrees(earth_l) + 180.0
    beta = -math.degrees(earth_b)
    # VSOP87 → FK5 (Meeus 25.9)
    lam_prime = theta - 1.397 * (t * 10) - 0.00031 * (t * 10) ** 2
    lam = theta - 0.09033 / 3600.0
    lam += 0.03916 * (math.cos(lam_prime * _DEG) + math.sin(lam_prime * _DEG)) * math.tan(beta * _DEG) / 3600.0
    # 장동 + 광행차
    lam += nutation_longitude_arcsec(jde) / 3600.0
    lam -= 20.4898 / earth_r / 3600.0
    return lam % 360.0


def ut_to_tt(jd_ut: float) -> float:
    year = 2000.0 + (jd_ut - J2000) / 365.25
    return jd_ut + delta_t_seconds(year) / 86400.0


def tt_to_ut(jde: float) -> float:
    year = 2000.0 + (jde - J2000) / 365.25
    return jde - delta_t_seconds(year) / 86400.0


def solve_solar_longitude(target_deg: float, year: int, guess_jde: float | None = None,
                          tol: float = 1e-9, max_iter: int = 60) -> float:
    """태양 겉보기 황경이 target_deg 가 되는 순간의 JDE(TT)를 뉴턴 반복으로 찾는다."""
    target = target_deg % 360.0
    if guess_jde is None:
        # 1월 1일 태양 황경 ≈ 280도
        offset = (target - 280.0) % 360.0
        guess_jde = julian_day(year, 1, 1.0) + offset * 365.2422 / 360.0
    jde = guess_jde
    for _ in range(max_iter):
        diff = (target - sun_longitude_degrees(jde) + 180.0) % 360.0 - 180.0
        if abs(diff) < tol:
            return jde
        eps = 0.5
        rate = ((sun_longitude_degrees(jde + eps) - sun_longitude_degrees(jde - eps)) % 360.0) / (2 * eps)
        jde += diff / rate
    raise RuntimeError("태양 황경 역산이 수렴하지 않았습니다")
