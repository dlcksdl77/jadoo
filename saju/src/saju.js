// 사주(만세력) 계산 엔진
//
// 핵심 원칙
// - 년주·월주·대운은 "절기"가 기준이므로 출생 순간(절대 시각)으로 계산한다.
//   lunar-javascript 는 중국 표준시(UTC+8) 기준으로 절기를 계산하므로,
//   한국 시각을 UTC 로 바꾼 뒤 UTC+8 벽시계 시각으로 넘긴다.
// - 일주·시주는 해가 뜨고 지는 "그 지역의 시간"이 기준이므로
//   출생지 경도로 보정한 지방평균태양시(진태양시 근사)로 계산한다. (옵션으로 끌 수 있음)
// - 한국의 과거 표준시(UTC+8:30 시절)와 서머타임(1948~51, 1955~60, 1987~88)은
//   Intl 의 Asia/Seoul 시간대 데이터로 자동 반영한다.

import lunarPkg from 'lunar-javascript';

const { Solar, Lunar } = lunarPkg;

export const STEMS = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'];
export const STEMS_KO = ['갑', '을', '병', '정', '무', '기', '경', '신', '임', '계'];
export const BRANCHES = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
export const BRANCHES_KO = ['자', '축', '인', '묘', '진', '사', '오', '미', '신', '유', '술', '해'];
export const ZODIAC_KO = ['쥐', '소', '호랑이', '토끼', '용', '뱀', '말', '양', '원숭이', '닭', '개', '돼지'];

// 오행: 0 목, 1 화, 2 토, 3 금, 4 수
export const ELEMENTS_KO = ['목', '화', '토', '금', '수'];
export const ELEMENTS_HANJA = ['木', '火', '土', '金', '水'];
const STEM_ELEMENT = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4];
const BRANCH_ELEMENT = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4];
// 음양: 0 양, 1 음
const STEM_YINYANG = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1];

// 지장간 (여기·중기·정기 순, 마지막이 정기)
const HIDDEN_STEMS = [
  [9], // 子: 癸
  [9, 7, 5], // 丑: 癸 辛 己
  [4, 2, 0], // 寅: 戊 丙 甲
  [1], // 卯: 乙
  [1, 9, 4], // 辰: 乙 癸 戊
  [4, 6, 2], // 巳: 戊 庚 丙
  [2, 5, 3], // 午: 丙 己 丁
  [3, 1, 5], // 未: 丁 乙 己
  [4, 8, 6], // 申: 戊 壬 庚
  [7], // 酉: 辛
  [7, 3, 4], // 戌: 辛 丁 戊
  [4, 0, 8], // 亥: 戊 甲 壬
];

// 12운성 (일간 기준). 양간은 순행, 음간은 역행.
const TWELVE_STAGES = ['장생', '목욕', '관대', '건록', '제왕', '쇠', '병', '사', '묘', '절', '태', '양'];
const CHANGSAENG_BRANCH = [11, 6, 2, 9, 2, 9, 5, 0, 8, 3]; // 각 천간의 장생 지지

export const SEOUL_LONGITUDE = 126.978;
const KST_MERIDIAN = 135; // UTC+9 의 기준 경도

const pad = (n) => String(n).padStart(2, '0');

/** Asia/Seoul 벽시계 시각 → UTC 밀리초 (과거 표준시·서머타임 반영) */
export function seoulWallTimeToUtcMs(y, m, d, hh, mm) {
  const asUtc = Date.UTC(y, m - 1, d, hh, mm);
  let guess = asUtc - 9 * 3600e3;
  for (let i = 0; i < 3; i++) {
    const offset = seoulOffsetMinutes(guess);
    const next = asUtc - offset * 60e3;
    if (next === guess) break;
    guess = next;
  }
  return guess;
}

const offsetFormatter = new Intl.DateTimeFormat('en-US', {
  timeZone: 'Asia/Seoul',
  timeZoneName: 'longOffset',
});

/** 해당 UTC 순간의 Asia/Seoul UTC 오프셋(분) */
export function seoulOffsetMinutes(utcMs) {
  const part = offsetFormatter.formatToParts(new Date(utcMs)).find((p) => p.type === 'timeZoneName');
  const match = /GMT([+-])(\d{2}):?(\d{2})?/.exec(part?.value ?? '');
  if (!match) return 540;
  const sign = match[1] === '-' ? -1 : 1;
  return sign * (Number(match[2]) * 60 + Number(match[3] ?? 0));
}

function utcParts(ms) {
  const dt = new Date(ms);
  return {
    year: dt.getUTCFullYear(),
    month: dt.getUTCMonth() + 1,
    day: dt.getUTCDate(),
    hour: dt.getUTCHours(),
    minute: dt.getUTCMinutes(),
  };
}

/** 율리우스 적일(JDN). 일진 계산용 */
function julianDayNumber(y, m, d) {
  const a = Math.floor((14 - m) / 12);
  const yy = y + 4800 - a;
  const mm = m + 12 * a - 3;
  return d + Math.floor((153 * mm + 2) / 5) + 365 * yy + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) - 32045;
}

/** 60갑자 일진 인덱스 (甲子 = 0). 2000-01-01 = 戊午(54) 기준 */
export function dayCycleIndex(y, m, d) {
  const diff = julianDayNumber(y, m, d) - julianDayNumber(2000, 1, 1);
  return (((54 + diff) % 60) + 60) % 60;
}

function pillar(stem, branch) {
  return {
    stem,
    branch,
    hanja: STEMS[stem] + BRANCHES[branch],
    korean: STEMS_KO[stem] + BRANCHES_KO[branch],
    stemElement: ELEMENTS_KO[STEM_ELEMENT[stem]],
    branchElement: ELEMENTS_KO[BRANCH_ELEMENT[branch]],
  };
}

function pillarFromGanZhi(ganZhi) {
  return pillar(STEMS.indexOf(ganZhi[0]), BRANCHES.indexOf(ganZhi[1]));
}

/** 일간 기준 십신 */
export function tenGod(dayStem, otherStem) {
  const me = STEM_ELEMENT[dayStem];
  const other = STEM_ELEMENT[otherStem];
  const same = STEM_YINYANG[dayStem] === STEM_YINYANG[otherStem];
  const rel = (other - me + 5) % 5; // 0 같음, 1 내가 생함, 2 내가 극함, 3 나를 극함, 4 나를 생함
  return [
    same ? '비견' : '겁재',
    same ? '식신' : '상관',
    same ? '편재' : '정재',
    same ? '편관' : '정관',
    same ? '편인' : '정인',
  ][rel];
}

function branchTenGod(dayStem, branch) {
  const main = HIDDEN_STEMS[branch][HIDDEN_STEMS[branch].length - 1];
  return tenGod(dayStem, main);
}

export function twelveStage(dayStem, branch) {
  const start = CHANGSAENG_BRANCH[dayStem];
  const forward = STEM_YINYANG[dayStem] === 0;
  const steps = forward ? (branch - start + 12) % 12 : (start - branch + 12) % 12;
  return TWELVE_STAGES[steps];
}

/**
 * 사주 계산
 * @param {object} input
 * @param {number} input.year
 * @param {number} input.month
 * @param {number} input.day
 * @param {number} [input.hour]   0-23. timeUnknown 이면 무시
 * @param {number} [input.minute]
 * @param {'solar'|'lunar'} [input.calendar='solar']
 * @param {boolean} [input.isLeapMonth=false] 음력 윤달 여부
 * @param {'M'|'F'} input.gender
 * @param {boolean} [input.timeUnknown=false] 태어난 시를 모를 때
 * @param {number} [input.longitude=126.978] 출생지 경도 (기본 서울)
 * @param {boolean} [input.useLocalSolarTime=true] 경도 보정(지방시) 적용 여부
 * @param {'unified'|'split'} [input.jasi='unified']
 *   unified: 23시부터 다음 날로 본다(통자시). split: 23~24시는 일주를 그날로 두고 시주만 다음 날 子시(야자시).
 */
export function calculateSaju(input) {
  const {
    gender,
    calendar = 'solar',
    isLeapMonth = false,
    timeUnknown = false,
    longitude = SEOUL_LONGITUDE,
    useLocalSolarTime = true,
    jasi = 'unified',
  } = input;
  if (gender !== 'M' && gender !== 'F') throw new Error('gender 는 M 또는 F 여야 합니다');

  // 1. 양력 날짜 확정
  let solarDate;
  if (calendar === 'lunar') {
    const lunar = Lunar.fromYmd(input.year, isLeapMonth ? -input.month : input.month, input.day);
    const s = lunar.getSolar();
    solarDate = { year: s.getYear(), month: s.getMonth(), day: s.getDay() };
  } else {
    solarDate = { year: input.year, month: input.month, day: input.day };
  }

  // 시를 모르면 정오로 두고 년·월·일주만 신뢰한다
  const hour = timeUnknown ? 12 : input.hour ?? 12;
  const minute = timeUnknown ? 0 : input.minute ?? 0;

  // 2. 출생 순간(UTC)
  const utcMs = seoulWallTimeToUtcMs(solarDate.year, solarDate.month, solarDate.day, hour, minute);
  const civilOffset = seoulOffsetMinutes(utcMs);

  // 3. 년주·월주·대운: UTC+8 벽시계로 lunar-javascript 에 전달
  const cst = utcParts(utcMs + 8 * 3600e3);
  const cstSolar = Solar.fromYmdHms(cst.year, cst.month, cst.day, cst.hour, cst.minute, 0);
  const eightChar = cstSolar.getLunar().getEightChar();
  const yearP = pillarFromGanZhi(eightChar.getYear());
  const monthP = pillarFromGanZhi(eightChar.getMonth());

  // 4. 일주·시주: 지방평균태양시 (경도 1도 = 4분)
  const localOffsetMin = useLocalSolarTime ? longitude * 4 : civilOffset;
  const local = utcParts(utcMs + localOffsetMin * 60e3);
  let dayIdx = dayCycleIndex(local.year, local.month, local.day);
  let hourStemBaseIdx = dayIdx;
  if (!timeUnknown && local.hour === 23) {
    const nextDay = (dayIdx + 1) % 60;
    hourStemBaseIdx = nextDay;
    if (jasi === 'unified') dayIdx = nextDay;
  }
  const dayP = pillar(dayIdx % 10, dayIdx % 12);

  let hourP = null;
  if (!timeUnknown) {
    const hourBranch = Math.floor((local.hour + 1) / 2) % 12;
    const hourStem = ((hourStemBaseIdx % 10) * 2 + hourBranch) % 10;
    hourP = pillar(hourStem, hourBranch);
  }

  // 5. 십신·지장간·12운성
  const dayStem = dayP.stem;
  const decorate = (p, isDay = false) =>
    p && {
      ...p,
      stemTenGod: isDay ? '일간' : tenGod(dayStem, p.stem),
      branchTenGod: branchTenGod(dayStem, p.branch),
      hiddenStems: HIDDEN_STEMS[p.branch].map((s) => ({ hanja: STEMS[s], korean: STEMS_KO[s], tenGod: tenGod(dayStem, s) })),
      twelveStage: twelveStage(dayStem, p.branch),
    };

  const pillars = {
    year: decorate(yearP),
    month: decorate(monthP),
    day: decorate(dayP, true),
    hour: decorate(hourP),
  };

  // 6. 오행 분포 (천간·지지 8글자 기준, 시를 모르면 6글자)
  const elementCount = { 목: 0, 화: 0, 토: 0, 금: 0, 수: 0 };
  for (const p of Object.values(pillars)) {
    if (!p) continue;
    elementCount[ELEMENTS_KO[STEM_ELEMENT[p.stem]]] += 1;
    elementCount[ELEMENTS_KO[BRANCH_ELEMENT[p.branch]]] += 1;
  }

  // 7. 대운 (lunar-javascript: 1=남, 0=여)
  const yun = eightChar.getYun(gender === 'M' ? 1 : 0);
  const daeun = yun
    .getDaYun(11)
    .slice(1)
    .map((d) => ({
      ...pillarFromGanZhi(d.getGanZhi()),
      startYear: d.getStartYear(),
      endYear: d.getEndYear(),
      startAgeKorean: d.getStartAge(), // 세는 나이
      startAge: d.getStartYear() - solarDate.year, // 만 나이(해당 연도 생일 기준)
      tenGod: tenGod(dayStem, STEMS.indexOf(d.getGanZhi()[0])),
    }));

  // 8. 음력 표기 (참고: 중국 음력 기준이라 한국 음력과 아주 드물게 하루 차이가 날 수 있음)
  const lunarOfDate = Solar.fromYmd(solarDate.year, solarDate.month, solarDate.day).getLunar();

  return {
    input: { ...input, calendar, isLeapMonth, timeUnknown, longitude, useLocalSolarTime, jasi },
    solarDate: `${solarDate.year}-${pad(solarDate.month)}-${pad(solarDate.day)}`,
    lunarDate: {
      year: lunarOfDate.getYear(),
      month: Math.abs(lunarOfDate.getMonth()),
      day: lunarOfDate.getDay(),
      isLeapMonth: lunarOfDate.getMonth() < 0,
    },
    birthTimeCivil: timeUnknown ? null : `${pad(hour)}:${pad(minute)} (UTC${civilOffset >= 0 ? '+' : '-'}${pad(Math.floor(Math.abs(civilOffset) / 60))}:${pad(Math.abs(civilOffset) % 60)})`,
    birthTimeLocalSolar: timeUnknown ? null : `${local.year}-${pad(local.month)}-${pad(local.day)} ${pad(local.hour)}:${pad(local.minute)}`,
    zodiac: ZODIAC_KO[yearP.branch],
    pillars,
    dayMaster: {
      hanja: STEMS[dayStem],
      korean: STEMS_KO[dayStem],
      element: ELEMENTS_KO[STEM_ELEMENT[dayStem]],
      yinYang: STEM_YINYANG[dayStem] === 0 ? '양' : '음',
    },
    elementCount,
    daeun: {
      forward: yun.isForward(),
      startsAfter: { years: yun.getStartYear(), months: yun.getStartMonth(), days: yun.getStartDay() },
      list: daeun,
    },
  };
}
