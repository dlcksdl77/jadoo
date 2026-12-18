// 사용법: node scripts/demo.js 1990-05-15 10:30 M [lunar]
import { calculateSaju } from '../src/saju.js';

const [date, time, gender = 'M', cal] = process.argv.slice(2);
if (!date) {
  console.log('사용법: node scripts/demo.js YYYY-MM-DD [HH:MM|모름] M|F [lunar|leap]');
  process.exit(1);
}
const [year, month, day] = date.split('-').map(Number);
const timeUnknown = !time || time === '모름';
const [hour, minute] = timeUnknown ? [] : time.split(':').map(Number);
const r = calculateSaju({
  year, month, day, hour, minute, gender, timeUnknown,
  calendar: cal ? 'lunar' : 'solar',
  isLeapMonth: cal === 'leap',
});

const cols = [['시', r.pillars.hour], ['일', r.pillars.day], ['월', r.pillars.month], ['년', r.pillars.year]];
console.log(`양력 ${r.solarDate} / 음력 ${r.lunarDate.year}.${r.lunarDate.month}.${r.lunarDate.day}${r.lunarDate.isLeapMonth ? '(윤)' : ''} / ${r.zodiac}띠`);
if (r.birthTimeLocalSolar) console.log(`입력 시각 ${r.birthTimeCivil} → 지방시 ${r.birthTimeLocalSolar}`);
console.log('      ' + cols.map(([k]) => k.padEnd(6)).join(''));
console.log('십신  ' + cols.map(([, p]) => (p ? p.stemTenGod : '-').padEnd(5)).join(''));
console.log('천간  ' + cols.map(([, p]) => (p ? `${p.hanja[0]}(${p.korean[0]})` : '?').padEnd(5)).join(''));
console.log('지지  ' + cols.map(([, p]) => (p ? `${p.hanja[1]}(${p.korean[1]})` : '?').padEnd(5)).join(''));
console.log('십신  ' + cols.map(([, p]) => (p ? p.branchTenGod : '-').padEnd(5)).join(''));
console.log('운성  ' + cols.map(([, p]) => (p ? p.twelveStage : '-').padEnd(5)).join(''));
console.log(`일간: ${r.dayMaster.korean}${r.dayMaster.element}(${r.dayMaster.yinYang})  오행: ${Object.entries(r.elementCount).map(([k, v]) => `${k}${v}`).join(' ')}`);
console.log(`대운(${r.daeun.forward ? '순행' : '역행'}, 약 ${r.daeun.startsAfter.years}년 ${r.daeun.startsAfter.months}개월 후 시작):`);
console.log('  ' + r.daeun.list.map((d) => `${d.startAge}세 ${d.korean}`).join(' · '));
