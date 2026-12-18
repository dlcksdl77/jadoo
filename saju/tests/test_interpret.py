"""AI 풀이 모듈: 실제 API 를 부르지 않고 요청 모양만 검사한다."""

import json
from datetime import datetime
from types import SimpleNamespace

from saju_engine import BirthData, calculate_chart
from saju_engine.interpret import DEFAULT_TOPICS, MODEL, build_messages, interpret
from saju_engine.solar_terms import KST

TODAY = datetime(2026, 12, 18, tzinfo=KST)


def _chart():
    return calculate_chart(BirthData(1990, 2, 6, 10, 30, gender="male"), annual_from=2026)


def test_messages_carry_computed_chart_and_topics():
    msg = build_messages(_chart(), DEFAULT_TOPICS, today=TODAY)[0]["content"]
    payload = json.loads(msg.split("<chart>\n")[1].split("\n</chart>")[0])
    assert payload["pillars"]["day"] == {"stem": "壬", "branch": "寅"}
    assert payload["today"] == "2026-12-18"
    assert payload["annual"][0]["pillar"] == "丙午"
    assert len(payload["this_year_months"]) == 12
    assert "generated_at" not in payload
    assert "성격, 재물, 연애, 진로, 직업, 적성" in msg


class _FakeStream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self.message


class _FakeClient:
    def __init__(self, message):
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))
        self._message = message

    def _stream(self, **kwargs):
        self.calls.append(kwargs)
        return _FakeStream(self._message)


def test_interpret_request_shape():
    reply = SimpleNamespace(stop_reason="end_turn", content=[
        SimpleNamespace(type="thinking", thinking=""),
        SimpleNamespace(type="text", text="## 성격\n..."),
    ])
    client = _FakeClient(reply)
    text = interpret(_chart(), ["성격"], client=client, today=TODAY)
    assert text == "## 성격\n..."
    call = client.calls[0]
    assert call["model"] == MODEL
    assert call["thinking"] == {"type": "adaptive"}
    assert call["fallbacks"] == "default"
    assert "temperature" not in call


def test_interpret_refusal_raises():
    import pytest

    client = _FakeClient(SimpleNamespace(stop_reason="refusal", content=[]))
    with pytest.raises(RuntimeError):
        interpret(_chart(), ["성격"], client=client, today=TODAY)
