// 공개 데이터: 기대값 일치, 민감 필드 제외, 동시 호출 합치기, 실패 격리 (학교 서버 호출 없음)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SejongPublicData } from '../dist/esm/publicData/client.js';
import { readFixture } from './helpers.mjs';
import { toCount, toNumber } from '../dist/esm/publicData/rowReader.js';

const readPublicFixture = (fileName) => readFixture(`public_data/${fileName}`);
const toCamelCase = (name) => name.replace(/_([a-z])/g, (_, letter) => letter.toUpperCase());
// expected(snake_case) > camelCase, extra 안의 키는 학교 원문이라 변환하지 않음
const camelizeKeys = (value) => {
  if (Array.isArray(value)) return value.map(camelizeKeys);
  if (value === null || typeof value !== 'object') return value;
  return Object.fromEntries(Object.entries(value).map(([key, inner]) => [toCamelCase(key), key === 'extra' ? inner : camelizeKeys(inner)]));
};
const expected = camelizeKeys(JSON.parse(readPublicFixture('expected_public_data.json')));

const SIS = 'https://sjpt.sejong.ac.kr/sch/sch/ext/SueOpenTimeQ/';
const HOMEPAGE = 'https://www.sejong.ac.kr/kor/';
const DORMITORY = 'https://happydorm.sejong.ac.kr/';

// URL 앞부분 > fixture 파일명 (SIS doOnload 는 세 소스가 공유)
const fixtureNameByUrlPrefix = {
  [`${SIS}doOnload.do`]: 'reference_onload.json',
  [`${SIS}doYearsmtlist.do`]: 'reference_terms.json',
  [`${SIS}doLesndeptgroup.do`]: 'reference_departments.json',
  [`${SIS}doList.do`]: 'lectures.json',
  'https://www.sejong.ac.kr/curriculum/getCurriculumOneKor.do': 'curriculum_course.json',
  [`${HOMEPAGE}academics/academic-calendar.do`]: 'calendar.json',
  'https://graduate.sejong.ac.kr/': 'graduate_calendar.json',
  [`${DORMITORY}food/indexFoodList.do`]: 'dormitory_menu.json',
  [`${DORMITORY}bbs/getBbsList.do`]: 'dormitory_notices.json',
  [`${HOMEPAGE}unilife/cafeteria-info.do`]: 'cafeteria.json',
  [`${HOMEPAGE}intro/campus-map.do`]: 'campus_places.json',
  'https://do.sejong.ac.kr/ko/process/schedule/getEvents': 'extracurricular_events.json',
};

// 요청 기록 + 응답 교체 가능한 가짜 세션 (outcome: { status, body } 또는 Error)
function createPublicData({ options = {}, outcome, delayMilliseconds = 0 } = {}) {
  const requests = [];
  const clock = { now: 1_000_000 };
  const session = {
    async request(method, url, requestOptions = {}) {
      requests.push({ method, url, headers: requestOptions.headers, body: requestOptions.body });
      if (delayMilliseconds) await new Promise((resolve) => setTimeout(resolve, delayMilliseconds));
      const current = typeof outcome === 'function' ? outcome(url) : outcome;
      if (current instanceof Error) throw current;
      if (current) return { status: current.status, body: Buffer.from(current.body, 'utf8') };
      const prefix = Object.keys(fixtureNameByUrlPrefix).find((candidate) => url.startsWith(candidate));
      return { status: 200, body: Buffer.from(readPublicFixture(fixtureNameByUrlPrefix[prefix]), 'utf8') };
    },
  };
  const publicData = new SejongPublicData({ ...options, _sessionFactory: () => session, _nowMilliseconds: () => clock.now });
  return { publicData, requests, clock };
}

const TERM = { categoryCode: '20', year: '2099', semesterCode: '20' };
const callBySource = {
  organizationCategories: (p) => p.organizationCategories(),
  terms: (p) => p.terms('20'),
  departments: (p) => p.departments(TERM),
  courseTypes: (p) => p.courseTypes(),
  selectiveDomains: (p) => p.selectiveDomains(),
  lectures: (p) => p.lectures({ ...TERM, departmentCode: '9101' }),
  curriculumCourses: (p) => p.curriculumCourses({ departmentCode: '9101', courseNumber: '900001' }),
  calendar: (p) => p.calendar({ start: '2099-10-01', end: '2099-10-31' }),
  graduateCalendar: (p) => p.graduateCalendar({ siteId: 'graduate', year: 2099, month: 10 }),
  dormitoryMenu: (p) => p.dormitoryMenu(),
  dormitoryNotices: (p) => p.dormitoryNotices(),
  cafeteriaMenu: (p) => p.cafeteriaMenu(1),
  cafeteriaPlaces: (p) => p.cafeteriaPlaces(),
  campusPlaces: (p) => p.campusPlaces(),
  extracurricularEvents: (p) => p.extracurricularEvents({ start: '2099-10-01', end: '2099-10-31' }),
};

test('every source matches expected_public_data', async () => {
  for (const [sourceName, call] of Object.entries(callBySource)) {
    const { publicData } = createPublicData();
    assert.deepEqual(await call(publicData), expected[sourceName], sourceName);
  }
});

test('extra never contains deny list fields', async () => {
  const { publicData } = createPublicData();
  const deniedKeys = ['CD_ALIAS1', 'CD_ALIAS2', 'CD_ALIAS3', 'CD_ALIAS1_ENG', 'regname', 'regid', 'STACK_TRACE'];
  const results = [await publicData.organizationCategories(), await publicData.lectures({ ...TERM, courseName: '예시' }), await publicData.departments(TERM)];
  for (const row of results.flat()) for (const key of deniedKeys) assert.ok(!(key in row.extra), key);
  assert.deepEqual((await publicData.organizationCategories())[0].extra, { PRT_ORD: '1' });
  assert.equal(JSON.stringify(await publicData.dormitoryNotices()).includes('regname'), false);
});

const failureOutcomes = {
  'connection failure': () => new Error('ECONNREFUSED'),
  'server error status': () => ({ status: 500, body: '{"items":[]}' }),
  'not json': () => ({ status: 200, body: '<html>maintenance</html>' }),
  'expected key missing': () => ({ status: 200, body: '{"other":[]}' }),
  'submit error object': () => ({ status: 200, body: '{"_SUBMIT_ERROR_":{"STACK_TRACE":"internal secret"}}' }),
};

test('failure isolation: every failure kind returns an empty value', async () => {
  for (const [label, makeOutcome] of Object.entries(failureOutcomes)) {
    for (const [sourceName, call] of Object.entries(callBySource)) {
      const { publicData } = createPublicData({ outcome: makeOutcome });
      const emptyValue = sourceName === 'dormitoryNotices' ? { total: 0, pinned: [], items: [] } : [];
      assert.deepEqual(await call(publicData), emptyValue, `${label} / ${sourceName}`);
    }
  }
});

test('concurrent calls with the same arguments share one request', async () => {
  const { publicData, requests } = createPublicData({ delayMilliseconds: 20 });
  const results = await Promise.all([publicData.campusPlaces(), publicData.campusPlaces(), publicData.campusPlaces()]);
  assert.equal(requests.length, 1);
  assert.deepEqual(results[0], expected.campusPlaces);
  assert.deepEqual(results[2], expected.campusPlaces);
});

test('numbers are read the same way in every language', () => {
  const rows = [['12abc', 0, 0], ['1e3', 1000, 1000], ['Infinity', 0, 0], ['1e10', 0, 1e10], ['NaN', 0, 0], [' 12.9 ', 12, 12.9]];
  for (const [text, count, decimal] of rows) assert.deepEqual([toCount(text), toNumber(text)], [count, decimal], text);
});
