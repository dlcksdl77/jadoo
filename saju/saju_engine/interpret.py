"""AI 풀이: 계산 결과(Chart)를 Claude 에게 넘겨 주제별 풀이를 받는다.

계산은 엔진이, 해석은 모델이 맡는다. 모델에게는 계산된 값만 주고 다시 계산하지 않게 한다.
실행에는 `pip install "saju-engine[ai]"` 와 Anthropic 자격 증명(`ant auth login` 또는
ANTHROPIC_API_KEY)이 필요하다.

    python -m saju_engine.interpret --birth 1990-02-06 --time 10:30 --gender male
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from typing import Any

from .chart import Chart, calculate_chart
from .luck_cycles import monthly_luck
from .pillars import BirthData
from .solar_terms import KST

MODEL = "claude-opus-5-5"
DEFAULT_TOPICS = ("성격", "재물", "연애", "진로", "직업", "적성")

SYSTEM_PROMPT = """\
당신은 경험 많은 명리학 상담가입니다. 사용자의 사주 계산 결과(JSON)를 받아 한국어로 풀이합니다.

원칙
- 계산은 이미 끝났습니다. 간지·십성·12운성·오행·신살·대운 값은 주어진 JSON 을 그대로 쓰고, 다시 계산하거나 바꾸지 마세요.
- 근거를 붙이세요. 각 주장마다 어떤 글자·십성·오행에서 나온 판단인지 짧게 밝힙니다. (예: "월지 寅 식신이 일지에도 있어…")
- 일간의 강약과 오행의 치우침을 먼저 짚고, 그 판단을 주제별 풀이의 바탕으로 씁니다.
- 신살은 보조 근거로만 쓰고, 신살 하나로 길흉을 단정하지 마세요.
- 대운과 세운은 주제와 관련 있을 때 시기를 들어 설명합니다. 나이는 JSON 의 기준(만 나이)을 따릅니다.
- 겁주거나 단정하는 표현(반드시, 절대, 불행해진다 등)은 쓰지 말고, 강점과 주의할 점을 균형 있게 씁니다.
- 건강·법률·투자처럼 전문가 판단이 필요한 일은 사주만으로 결정하지 말라고 한 줄로 덧붙입니다.
- 시주가 없으면(time_known=false) 시주 없이 본다는 점을 처음에 밝힙니다.

형식
- 마크다운. 맨 위에 '한눈에 보기' 3~5줄, 그다음 요청받은 주제마다 '## 주제' 섹션.
- 각 섹션은 근거 → 풀이 → 실천 팁 순서로, 3~6문단 이내.
"""


def build_payload(chart: Chart, *, today: datetime | None = None) -> dict[str, Any]:
    """모델에 넘길 계산 결과. 풀이에 필요 없는 필드는 뺀다."""
    data = chart.to_dict()
    data.pop("generated_at", None)
    today = today or datetime.now(KST)
    data["today"] = today.date().isoformat()
    data["this_year_months"] = monthly_luck(today.year, chart.pillars.day_master)
    return data


def build_messages(chart: Chart, topics: tuple[str, ...] | list[str], *,
                   today: datetime | None = None) -> list[dict[str, Any]]:
    payload = json.dumps(build_payload(chart, today=today), ensure_ascii=False, indent=1)
    ask = ", ".join(topics)
    return [{
        "role": "user",
        "content": f"<chart>\n{payload}\n</chart>\n\n다음 주제로 풀이해 주세요: {ask}",
    }]


def interpret(chart: Chart, topics: tuple[str, ...] | list[str] = DEFAULT_TOPICS, *,
              client: Any = None, effort: str = "high", today: datetime | None = None) -> str:
    """주제별 풀이를 마크다운 문자열로 돌려준다."""
    if client is None:
        import anthropic

        client = anthropic.Anthropic()
    # 긴 출력이라 스트리밍으로 받고, 정책상 거절되면 서버가 다른 모델로 이어 받게 한다.
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=32000,
        system=SYSTEM_PROMPT,
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=build_messages(chart, topics, today=today),
    ) as stream:
        message = stream.get_final_message()
    if message.stop_reason == "refusal":
        raise RuntimeError("모델이 이 요청의 풀이를 거절했습니다")
    text = "".join(block.text for block in message.content if block.type == "text")
    if message.stop_reason == "max_tokens":
        text += "\n\n_(풀이가 길어 중간에 끊겼습니다)_"
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="saju_engine.interpret", description="사주 AI 풀이")
    ap.add_argument("--birth", required=True, help="YYYY-MM-DD")
    ap.add_argument("--time", help="HH:MM (모르면 생략)")
    ap.add_argument("--gender", choices=["male", "female"], required=True)
    ap.add_argument("--lunar", action="store_true")
    ap.add_argument("--leap", action="store_true")
    ap.add_argument("--longitude", type=float)
    ap.add_argument("--topics", default=",".join(DEFAULT_TOPICS), help="쉼표로 구분")
    ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--dry-run", action="store_true", help="모델에 보낼 내용만 출력")
    args = ap.parse_args(argv)

    y, m, d = (int(v) for v in args.birth.split("-"))
    hour = minute = None
    if args.time:
        hour, minute = (int(v) for v in args.time.split(":"))
    birth = BirthData(y, m, d, hour, minute or 0, gender=args.gender,
                      calendar="lunar" if args.lunar else "solar", is_leap_month=args.leap,
                      longitude=args.longitude)
    today = datetime.now(KST)
    chart = calculate_chart(birth, annual_from=today.year)
    topics = [t.strip() for t in args.topics.split(",") if t.strip()]
    if args.dry_run:
        print(SYSTEM_PROMPT)
        print(build_messages(chart, topics, today=today)[0]["content"])
        return 0
    print(interpret(chart, topics, effort=args.effort, today=today))
    return 0


if __name__ == "__main__":
    sys.exit(main())
