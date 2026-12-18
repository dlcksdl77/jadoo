import json

from saju_engine import SCHEMA_VERSION, BirthData, Chart, calculate_chart, monthly_luck


def test_major_luck_male():
    male = calculate_chart(BirthData(1990, 5, 15, 14, 30, gender="male"))
    L = male.luck
    assert L.direction == "순행"
    assert L.reference_term == "망종"
    assert abs(L.days_to_term - 21.72) < 0.05
    assert abs(L.start_age - 7.24) < 0.05
    assert [m.text for m in L.major[:5]] == ["壬午", "癸未", "甲申", "乙酉", "丙戌"]
    assert (L.major[0].stem_ten_god, L.major[0].branch_ten_god) == ("식신", "정관")
    assert L.major[0].start_date.strftime("%Y-%m") == "1997-08"


def test_major_luck_female():
    L = calculate_chart(BirthData(1990, 5, 15, 14, 30, gender="female")).luck
    assert L.direction == "역행"
    assert L.reference_term == "입하"
    assert abs(L.days_to_term - 9.45) < 0.05
    assert abs(L.start_age - 3.15) < 0.05
    assert L.major[0].text == "庚辰"


def test_direction_uses_saju_year():
    # 2026-01-20 은 아직 을사년(음간) → 남자 역행
    assert calculate_chart(BirthData(2026, 1, 20, 12, 0, gender="male")).luck.direction == "역행"


def test_monthly_luck_2026():
    months = monthly_luck(2026)
    assert [m["pillar"] for m in months[:6]] == ["庚寅", "辛卯", "壬辰", "癸巳", "甲午", "乙未"]
    assert months[0]["start"] == "2026-02-04 05:02"
    assert months[-1]["term"] == "소한" and months[-1]["start"].startswith("2027-01-05")
    assert len(months) == 12


def test_annual_luck():
    chart = calculate_chart(BirthData(1990, 5, 15, 14, 30, gender="male"), annual_from=2026)
    y = chart.annual[0]
    assert (y["year"], y["age"], y["pillar"]) == (2026, 36, "丙午")
    assert (y["stem_ten_god"], y["branch_ten_god"], y["twelve_stage"]) == ("편관", "정관", "목욕")


def test_json_schema():
    chart = calculate_chart(BirthData(1990, 5, 15, 14, 30, gender="male"))
    payload = json.loads(chart.to_json())
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["pillars"]["year"] == {"stem": "庚", "branch": "午"}
    assert payload["input"]["gender"] == "male"
    assert payload["meta"]["moment"] == "1990-05-15T14:30+09:00"
    assert payload["meta"]["day_boundary"] == "midnight"
    assert len(payload["luck"]["major"]) == 10
    again = Chart.from_dict(payload)
    assert str(again.pillars) == str(chart.pillars)
