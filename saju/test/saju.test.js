import { test } from 'node:test';
import assert from 'node:assert/strict';
import lunarPkg from 'lunar-javascript';
import { calculateSaju, dayCycleIndex, tenGod, twelveStage, STEMS, BRANCHES } from '../src/saju.js';

const { Solar } = lunarPkg;
const hanja = (r) => ['year', 'month', 'day', 'hour'].map((k) => r.pillars[k]?.hanja ?? null);

test('2000-01-01 12:00 서울 → 己卯 丙子 戊午 戊午', () => {
  const r = calculateSaju({ year: 2000, month: 1, day: 1, hour: 12, minute: 0, gender: 'M' });
  assert.deepEqual(hanja(r), ['己卯', '丙子', '戊午', '戊午']);
  assert.equal(r.zodiac, '토끼');
  assert.equal(r.dayMaster.korean, '무');
});

test('입춘(2024-02-04 17:27 KST) 전후로 년주·월주가 바뀐다', () => {
  const before = calculateSaju({ year: 2024, month: 2, day: 4, hour: 17, minute: 20, gender: 'F' });
  const after = calculateSaju({ year: 2024, month: 2, day: 4, hour: 17, minute: 35, gender: 'F' });
  assert.deepEqual(hanja(before).slice(0, 2), ['癸卯', '乙丑']);
  assert.deepEqual(hanja(after).slice(0, 2), ['甲辰', '丙寅']);
});

test('일진이 lunar-javascript 와 1900~2100년 전 구간에서 일치한다', () => {
  for (let y = 1900; y <= 2100; y += 1) {
    for (const [m, d] of [[1, 1], [3, 15], [6, 30], [9, 9], [12, 31]]) {
      const expected = Solar.fromYmdHms(y, m, d, 12, 0, 0).getLunar().getEightChar().getDay();
      const idx = dayCycleIndex(y, m, d);
      assert.equal(STEMS[idx % 10] + BRANCHES[idx % 12], expected, `${y}-${m}-${d}`);
    }
  }
});

test('서머타임(1988년 여름)과 UTC+8:30 시절(1957년)을 반영한다', () => {
  const dst = calculateSaju({ year: 1988, month: 7, day: 1, hour: 10, minute: 0, gender: 'M' });
  assert.match(dst.birthTimeCivil, /UTC\+10:00/);
  // 10:00 KDT = 00:00 UTC → 서울 지방시 약 08:28 → 巳시가 아니라 辰시
  assert.equal(dst.pillars.hour.branch, 4);
  const old = calculateSaju({ year: 1957, month: 1, day: 1, hour: 12, minute: 0, gender: 'M' });
  assert.match(old.birthTimeCivil, /UTC\+08:30/);
});

test('경도 보정: 서울 13:20 출생은 지방시 12:48 이라 午시', () => {
  const r = calculateSaju({ year: 2010, month: 10, day: 10, hour: 13, minute: 20, gender: 'M' });
  assert.equal(r.pillars.hour.branch, 6);
  const noFix = calculateSaju({ year: 2010, month: 10, day: 10, hour: 13, minute: 20, gender: 'M', useLocalSolarTime: false });
  assert.equal(noFix.pillars.hour.branch, 7);
});

test('자시 처리: 통자시는 다음 날 일주, 야자시는 당일 일주 (시주는 같음)', () => {
  const base = { year: 2024, month: 3, day: 10, hour: 23, minute: 50, gender: 'F' };
  const unified = calculateSaju({ ...base, jasi: 'unified' });
  const split = calculateSaju({ ...base, jasi: 'split' });
  const today = dayCycleIndex(2024, 3, 10);
  assert.equal(split.pillars.day.stem, today % 10);
  assert.equal(unified.pillars.day.stem, (today + 1) % 10);
  assert.equal(unified.pillars.hour.hanja, split.pillars.hour.hanja);
  assert.equal(unified.pillars.hour.branch, 0);
});

test('음력 입력(평달·윤달)을 양력으로 바꾼다', () => {
  assert.equal(calculateSaju({ year: 1990, month: 4, day: 21, calendar: 'lunar', gender: 'M', timeUnknown: true }).solarDate, '1990-05-15');
  const leap = calculateSaju({ year: 1990, month: 5, day: 1, calendar: 'lunar', isLeapMonth: true, gender: 'M', timeUnknown: true });
  assert.equal(leap.solarDate, '1990-06-23');
  assert.equal(leap.lunarDate.isLeapMonth, true);
});

test('시를 모르면 시주 없이 6글자로 오행을 센다', () => {
  const r = calculateSaju({ year: 1985, month: 8, day: 20, gender: 'F', timeUnknown: true });
  assert.equal(r.pillars.hour, null);
  assert.equal(Object.values(r.elementCount).reduce((a, b) => a + b, 0), 6);
});

test('대운: 양년생 남자는 순행, 첫 대운은 월주 다음 간지', () => {
  const r = calculateSaju({ year: 1990, month: 5, day: 15, hour: 10, minute: 30, gender: 'M' });
  assert.equal(r.pillars.year.hanja, '庚午');
  assert.equal(r.pillars.month.hanja, '辛巳');
  assert.equal(r.daeun.forward, true);
  assert.equal(r.daeun.list[0].hanja, '壬午');
  assert.equal(r.daeun.list.length, 10);
  const f = calculateSaju({ year: 1990, month: 5, day: 15, hour: 10, minute: 30, gender: 'F' });
  assert.equal(f.daeun.forward, false);
  assert.equal(f.daeun.list[0].hanja, '庚辰');
});

test('십신과 12운성', () => {
  const [갑, 을, 병, 경, 신, 계] = [0, 1, 2, 6, 7, 9];
  assert.equal(tenGod(갑, 경), '편관');
  assert.equal(tenGod(갑, 신), '정관');
  assert.equal(tenGod(갑, 병), '식신');
  assert.equal(tenGod(갑, 계), '정인');
  assert.equal(tenGod(갑, 을), '겁재');
  assert.equal(twelveStage(갑, 11), '장생');
  assert.equal(twelveStage(갑, 3), '제왕');
  assert.equal(twelveStage(을, 6), '장생');
  assert.equal(twelveStage(을, 2), '제왕');
});
