# saju_engine — 개인용 사주 웹사이트의 계산 엔진

생년월일시를 넣으면 사주 네 기둥, 십성·12운성·지장간, 오행·음양, 신살·공망, 대운·세운·월운을
계산해 JSON 으로 돌려주는 순수 파이썬 엔진입니다. 실행에는 외부 패키지가 필요 없습니다.

## 진행 상황

- [x] 1단계: 계산 엔진 + 검증 테스트
- [x] 2단계: AI 풀이 모듈 (`saju_engine/interpret.py`)
- [ ] 2단계: 서버 함수로 감싸기 (웹에서 호출, API 키는 서버에만)
- [ ] 3단계: 웹 화면 + 배포

## 사용

```bash
python -m saju_engine.cli chart --birth 1990-05-15 --time 14:30 --gender male
python -m saju_engine.cli chart --birth 1990-04-21 --lunar --gender female --json
python -m saju_engine.cli chart --birth 1990-05-15 --time 14:30 --gender male --longitude 126.98
python -m saju_engine.cli terms 2026
```

```python
from saju_engine import BirthData, calculate_chart
chart = calculate_chart(BirthData(1990, 5, 15, 14, 30, gender="male"))
print(chart.pillars)          # 庚午  辛巳  庚辰  癸未
print(chart.luck.start_age)   # 7.24...
chart.to_json()               # schema_version 1.0
```

## AI 풀이

```bash
pip install -e ".[ai]"
ant auth login            # 또는 ANTHROPIC_API_KEY 설정
python -m saju_engine.interpret --birth 1990-02-06 --time 10:30 --gender male
python -m saju_engine.interpret --birth 1990-02-06 --time 10:30 --gender male --topics 성격,재물 --dry-run
```

계산된 JSON 만 Claude(`claude-opus-5-5`)에 넘기고, 모델은 다시 계산하지 않고 근거를 붙여 풀이한다.
기본 주제는 성격·재물·연애·진로·직업·적성.

## 구조

| 모듈 | 역할 |
| --- | --- |
| `astro.py` | 율리우스일, ΔT, 장동(IAU 1980), VSOP87D 태양 겉보기 황경, 황경 역산 |
| `solar_terms.py` | 24절기 절입 시각(초 단위, 연도별 캐시), 사주 월 판정 |
| `lunar.py` | KASI 월력 데이터로 음양력 변환 (1900~2050) |
| `pillars.py` | 입력 정규화(옛 표준시·서머타임), 년·월·일·시주 |
| `ten_gods.py` | 십성, 12운성, 지장간, 오행, 음양, 신살, 공망 |
| `luck_cycles.py` | 대운(대운수 소수까지), 세운, 월운 |
| `chart.py` | 전체 결과와 JSON 직렬화 |
| `interpret.py` | Claude API 로 주제별 풀이 (선택 기능) |
| `tools/` | `_vsop87d.py`, `_kasi_lunar.py` 계수표 생성기 |

## 기본값 (바꿀 수 있음)

- 일주 경계: 자정 (`day_boundary="23h"` 로 23시 기준)
- 진태양시: 경도를 넣었을 때만 보정 (서울 126.98° → 약 -32분)
- 옛 표준시: 1908~11·1954~61년 UTC+8:30, 1987·88년 서머타임 반영. 1948~60년 서머타임은 자료가 엇갈려 제외
- 오행 분포: 표면 8글자(`elements`)와 지장간 0.5 가중(`elements_with_hidden`)을 함께 제공
- 대운 나이: 출생 시점 0세 기준(만 나이). 세는나이는 +1

## 검증 (`pytest`, 43개 통과)

| 항목 | 결과 |
| --- | --- |
| 태양 황경 vs JPL (2026 하지 무렵) | 0.075초각 차이 |
| 2026 절기 vs KASI | 6개 모두 32초 이내. 하지는 17:24:29.6 이라 반올림하면 17:24 (KASI 17:25) |
| 음력 왕복 1900~2050 | 55,121일 전부 일치, korean_lunar_calendar 와도 일치 |
| 일진 vs KASI | 7개 기준일 일치 |
| 1990-05-15 14:30 기준 예시 | 庚午 辛巳 庚辰 癸未, 대운수 남 7.24(망종 21.72일)·여 3.15(입하 9.45일), 신살 괴강·천을귀인 |

## 참고 자료와 다르게 한 부분

- 진태양시를 쓸 때도 년주·월주는 실제 출생 순간으로 절입과 비교한다. 경도 보정은 일주·시주에만 적용한다.
- 辰 의 지장간은 표준인 乙(여기)·癸(중기)·戊(정기)로 두었다. 그래서 辰 의 지지 십성은 정기 戊 기준이다.
- VSOP87D 계수는 IMCCE 원본과 같은 값을 담은 pymeeus 에서 생성했다(`tools/gen_vsop87.py`, 원본 `.ear` 파일도 읽을 수 있음).
  R(거리)은 광행차에만 쓰이므로 1e-5 AU 미만 항을 버렸다.
- 2026년 이후 ΔT 는 Espenak–Meeus 다항식을 2026년 실측값에 이어지게 내려서 쓴다.

## 개발

```bash
pip install -e ".[dev]"
pytest
python tools/gen_vsop87.py      # 계수표 다시 만들기
python tools/gen_kasi_lunar.py
```
