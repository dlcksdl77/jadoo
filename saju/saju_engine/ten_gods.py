"""원국 분석: 십성·12운성·지장간·오행·음양·신살·공망.

계산 결과와 근거만 낸다. 해석 문장은 만들지 않는다.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    BRANCH_ELEMENT,
    BRANCH_YANG,
    BRANCHES,
    ELEMENTS,
    HIDDEN_STEMS,
    POSITION_NAMES,
    STEM_ELEMENT,
    STEM_YANG,
    STEMS,
    TEN_GODS,
    TWELVE_STAGE_START,
    TWELVE_STAGES,
)
from .pillars import Pillar, Pillars

_ELEMENT_INDEX = {e: i for i, e in enumerate(ELEMENTS)}


def ten_god(day_stem: int, target_stem: int) -> str:
    """일간과 대상 천간의 십성."""
    day_el = _ELEMENT_INDEX[STEM_ELEMENT[day_stem]]
    tgt_el = _ELEMENT_INDEX[STEM_ELEMENT[target_stem]]
    same = STEM_YANG[day_stem] == STEM_YANG[target_stem]
    if day_el == tgt_el:
        return "비견" if same else "겁재"
    if (day_el + 1) % 5 == tgt_el:  # 내가 생한다
        return "식신" if same else "상관"
    if (day_el + 2) % 5 == tgt_el:  # 내가 극한다
        return "편재" if same else "정재"
    if (tgt_el + 2) % 5 == day_el:  # 대상이 나를 극한다
        return "편관" if same else "정관"
    return "편인" if same else "정인"  # 대상이 나를 생한다


def branch_ten_god(day_stem: int, branch: int) -> str:
    """지지의 십성. 지장간 정기(마지막 글자) 기준."""
    return ten_god(day_stem, HIDDEN_STEMS[branch][-1])


def twelve_stage(day_stem: int, branch: int) -> str:
    """일간 기준 12운성. 양간 순행, 음간 역행."""
    start = TWELVE_STAGE_START[day_stem]
    offset = (branch - start) % 12 if STEM_YANG[day_stem] else (start - branch) % 12
    return TWELVE_STAGES[offset]


def hidden_stems(branch: int, day_stem: int | None = None) -> list[dict[str, str]]:
    idxs = HIDDEN_STEMS[branch]
    names = ("여기", "중기", "정기") if len(idxs) == 3 else ("여기", "정기")
    out = []
    for name, idx in zip(names, idxs):
        item = {"role": name, "stem": STEMS[idx], "element": STEM_ELEMENT[idx]}
        if day_stem is not None:
            item["ten_god"] = ten_god(day_stem, idx)
        out.append(item)
    return out


def element_distribution(pillars: Pillars, include_hidden: bool = False) -> dict[str, float]:
    """오행 분포. 기본은 표면 글자만. include_hidden 이면 지장간을 0.5씩 더한다.

    0.5 는 정밀한 값이 아니라 관례다. 지장간이 표면 글자보다 약하게 작용한다는 뜻만 담는다.
    """
    counts = {e: 0.0 for e in ELEMENTS}
    for p in pillars.all:
        counts[p.stem_element] += 1.0
        counts[p.branch_element] += 1.0
        if include_hidden:
            for idx in HIDDEN_STEMS[p.branch]:
                counts[STEM_ELEMENT[idx]] += 0.5
    return counts


def yin_yang_balance(pillars: Pillars) -> dict[str, int]:
    yang = sum(STEM_YANG[p.stem] for p in pillars.all) + sum(BRANCH_YANG[p.branch] for p in pillars.all)
    return {"yang": yang, "yin": 2 * len(pillars.all) - yang}


# ---- 신살 -----------------------------------------------------------------

TRIAD_GROUP = {
    2: "인오술", 6: "인오술", 10: "인오술",
    8: "신자진", 0: "신자진", 4: "신자진",
    5: "사유축", 9: "사유축", 1: "사유축",
    11: "해묘미", 3: "해묘미", 7: "해묘미",
}
TRIAD_SINSAL = {
    "도화": {"인오술": "卯", "신자진": "酉", "사유축": "午", "해묘미": "子"},
    "역마": {"인오술": "申", "신자진": "寅", "사유축": "亥", "해묘미": "巳"},
    "화개": {"인오술": "戌", "신자진": "辰", "사유축": "丑", "해묘미": "未"},
}
# 일간 기준 표
NOBLE_TABLE = {  # 천을귀인
    0: ("丑", "未"), 4: ("丑", "未"), 6: ("丑", "未"),
    1: ("子", "申"), 5: ("子", "申"),
    2: ("亥", "酉"), 3: ("亥", "酉"),
    8: ("卯", "巳"), 9: ("卯", "巳"),
    7: ("寅", "午"),
}
MUNCHANG_TABLE = ("巳", "午", "申", "酉", "申", "酉", "亥", "子", "寅", "卯")  # 문창귀인
GEUMYEO_TABLE = ("辰", "巳", "未", "申", "未", "申", "戌", "亥", "丑", "寅")  # 금여

GOEGANG_DAYS = frozenset({"庚辰", "庚戌", "壬辰", "戊戌"})
BAEKHO_DAYS = frozenset({"甲辰", "乙未", "丙戌", "丁丑", "戊辰", "壬戌", "癸丑"})

SINSAL_NOTES = {
    "도화": "삼합 기준(년지·일지). 유파에 따라 년지만 보기도 한다.",
    "역마": "삼합 기준(년지·일지). 유파에 따라 년지만 보기도 한다.",
    "화개": "삼합 기준(년지·일지). 유파에 따라 년지만 보기도 한다.",
    "천을귀인": "일간 기준(甲戊庚 丑未, 乙己 子申, 丙丁 亥酉, 壬癸 卯巳, 辛 寅午). 표가 조금씩 다른 유파가 있다.",
    "문창귀인": "일간 기준 식신의 건록지 표.",
    "양인": "일간의 제왕지 기준. 유파에 따라 음간 자리를 다르게 보는 표가 있다.",
    "건록": "일간의 임관(건록)지 기준.",
    "금여": "일간 기준 표.",
    "괴강": "일주 기준 4개(경진·경술·임진·무술). 임술을 더하는 유파도 있다.",
    "백호": "일주 기준 7개(갑진·을미·병술·정축·무진·임술·계축).",
}


def _item(name: str, pos: int | str, char: str, basis: str) -> dict[str, str]:
    position = POSITION_NAMES[pos] if isinstance(pos, int) else pos
    return {"name": name, "position": position, "char": char, "basis": basis, "note": SINSAL_NOTES[name]}


def find_sinsal(pillars: Pillars) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    positioned = pillars.positioned
    seen: set[tuple[str, str]] = set()

    def add(item: dict[str, str]) -> None:
        key = (item["name"], item["position"])
        if key not in seen:
            seen.add(key)
            found.append(item)

    # 삼합 기준 살: 년지·일지를 기준으로, 기준 자리 자신은 제외
    for basis_pos, basis_branch in ((0, pillars.year.branch), (2, pillars.day.branch)):
        group = TRIAD_GROUP[basis_branch]
        for name, table in TRIAD_SINSAL.items():
            target = table[group]
            for pos, p in positioned:
                if p.ji == target and pos != basis_pos:
                    add(_item(name, pos, target, f"{POSITION_NAMES[basis_pos][:1]}지 {group} 삼합"))

    # 일간 기준 살
    dm = pillars.day_master
    yangin = next(b for b in range(12) if twelve_stage(dm, b) == "제왕")
    geonrok = next(b for b in range(12) if twelve_stage(dm, b) == "임관")
    stem_tables = {
        "천을귀인": NOBLE_TABLE[dm],
        "문창귀인": (MUNCHANG_TABLE[dm],),
        "양인": (BRANCHES[yangin],),
        "건록": (BRANCHES[geonrok],),
        "금여": (GEUMYEO_TABLE[dm],),
    }
    for name, targets in stem_tables.items():
        for pos, p in positioned:
            if p.ji in targets:
                add(_item(name, pos, p.ji, f"일간 {STEMS[dm]}"))

    # 일주로 보는 살
    if pillars.day.text in GOEGANG_DAYS:
        add(_item("괴강", 2, pillars.day.text, "일주"))
    if pillars.day.text in BAEKHO_DAYS:
        add(_item("백호", 2, pillars.day.text, "일주"))
    return found


def empty_branches(day_pillar: Pillar) -> tuple[int, int]:
    """일주 기준 공망 두 지지."""
    first = (day_pillar.cycle_index // 10 * 10) % 12
    return ((first + 10) % 12, (first + 11) % 12)


def gongmang(pillars: Pillars) -> dict[str, Any]:
    pair = empty_branches(pillars.day)
    hits = [POSITION_NAMES[pos] for pos, p in pillars.positioned if pos != 2 and p.branch in pair]
    return {"branches": [BRANCHES[b] for b in pair], "positions": hits, "basis": "일주 순중공망"}


def analyze(pillars: Pillars) -> dict[str, Any]:
    dm = pillars.day_master
    per_pillar = []
    for pos, p in pillars.positioned:
        per_pillar.append({
            "position": POSITION_NAMES[pos],
            "pillar": p.text,
            "korean": p.korean,
            "stem_ten_god": "일간" if pos == 2 else ten_god(dm, p.stem),
            "branch_ten_god": branch_ten_god(dm, p.branch),
            "hidden": hidden_stems(p.branch, dm),
            "twelve_stage": twelve_stage(dm, p.branch),
            "stem_element": p.stem_element,
            "branch_element": BRANCH_ELEMENT[p.branch],
        })
    counts = {name: 0 for name in TEN_GODS}
    for pp in per_pillar:
        if pp["stem_ten_god"] != "일간":
            counts[pp["stem_ten_god"]] += 1
        counts[pp["branch_ten_god"]] += 1
    return {
        "day_master": {"stem": STEMS[dm], "element": STEM_ELEMENT[dm], "yang": STEM_YANG[dm]},
        "per_pillar": per_pillar,
        "ten_god_counts": counts,
        "elements": element_distribution(pillars),
        "elements_with_hidden": element_distribution(pillars, include_hidden=True),
        "yin_yang": yin_yang_balance(pillars),
        "sinsal": find_sinsal(pillars),
        "gongmang": gongmang(pillars),
    }
