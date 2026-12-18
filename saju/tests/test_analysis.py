from saju_engine import BirthData, calculate_chart, compute_pillars, ten_god, twelve_stage
from saju_engine.pillars import pillar_of_index
from saju_engine.ten_gods import analyze, empty_branches


def test_ten_gods_for_gap():
    assert [ten_god(0, i) for i in range(10)] == [
        "비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]


def test_twelve_stages():
    assert twelve_stage(0, 11) == "장생"
    assert twelve_stage(0, 3) == "제왕"
    assert twelve_stage(1, 6) == "장생"
    assert twelve_stage(1, 5) == "목욕"


def test_gongmang():
    assert empty_branches(pillar_of_index(0)) == (10, 11)
    assert empty_branches(pillar_of_index(9)) == (10, 11)


def test_reference_analysis():
    a = analyze(compute_pillars(BirthData(1990, 5, 15, 14, 30, gender="male")))
    stems = [pp["stem_ten_god"] for pp in a["per_pillar"]]
    assert stems == ["비견", "겁재", "일간", "상관"]
    assert [pp["twelve_stage"] for pp in a["per_pillar"]] == ["목욕", "장생", "양", "관대"]
    assert a["elements_with_hidden"] == {"木": 1.0, "火": 4.0, "土": 4.0, "金": 3.5, "水": 1.5}
    assert a["yin_yang"] == {"yang": 4, "yin": 4}
    names = {(s["name"], s["position"]) for s in a["sinsal"]}
    assert names == {("괴강", "일주"), ("천을귀인", "시주")}
    assert a["gongmang"]["branches"] == ["申", "酉"]


def test_branch_ten_god_uses_main_qi():
    a = analyze(compute_pillars(BirthData(1990, 5, 15, 14, 30)))
    # 午 정기 丁 → 정관, 巳 정기 丙 → 편관, 未 정기 己 → 정인
    gods = [pp["branch_ten_god"] for pp in a["per_pillar"]]
    assert gods[0] == "정관" and gods[1] == "편관" and gods[3] == "정인"
    # 辰 정기는 戊(표준 지장간 乙癸戊) → 편인. 교안 원국표는 癸(상관)로 적고 있다.
    assert gods[2] == "편인"
