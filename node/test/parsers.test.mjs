// spec/fixtures 파싱 결과 == 기대값 (Java, Python 과 같은 기준)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ensurePortalLoginAccepted, parseClassicReading, parseSisUserInfo, parseStudentInfo } from '../dist/esm/auth/parsers.js';
import { SejongAuthError } from '../dist/esm/common/errors.js';
import { readExpected, readFixture } from './helpers.mjs';

test('parseDhcFixture', () => {
  const html = readFixture('dhc_status.html');
  const expected = readExpected('expected_dhc.json');

  assert.deepEqual(parseStudentInfo(html), expected.studentInfo);
  assert.deepEqual(parseClassicReading(html), expected.classicReading);
});

test('parseSisFixture', () => {
  assert.deepEqual(parseSisUserInfo(readFixture('sis_user_info.json')), readExpected('expected_sis.json'));
});

test('sisSchoolCodesPreferDepartmentCodeAndNeverExposeSensitiveFields', () => {
  const root = JSON.parse(readFixture('sis_user_info.json'));
  root.dm_UserInfoGam.DEPT_NO = 'OTHER';
  assert.equal(parseSisUserInfo(JSON.stringify(root)).departmentCode, '1234567');

  delete root.dm_UserInfoSch.DEPT_CD;
  const userInfo = parseSisUserInfo(JSON.stringify(root));
  assert.equal(userInfo.departmentCode, 'OTHER');
  for (const excluded of ['RUNNING', 'IP', 'PWD_YN', 'ID_YN', 'PASS_VALID', 'VALID_FLAG', 'CD_ALIAS', 'RESI', 'ADDR', 'BANK']) {
    assert.ok(!Object.keys(userInfo.extra).join(' ').includes(excluded), excluded);
  }
  const sensitiveValues = ['synthetic-session-value', '203.0.113.1', 'synthetic staff name', '000000-0000000'];
  assert.ok(Object.values(userInfo.extra).every((value) => !sensitiveValues.includes(value)));
});

// 포털 로그인 판정값 > 에러 코드 (포털 화면과 같은 분기, spec/fixtures/expected_portal_login.json)
const portalLoginCodeByResult = Object.entries(readExpected('expected_portal_login.json')).filter(([key]) => !key.startsWith('_'));
const portalLoginBody = (resultValue) => readFixture('portal_login_erridpwd.html').replace("var result = 'erridpwd'", `var result = '${resultValue}'`);
const throwsWithCode = (action, code) => assert.throws(action, (error) => error instanceof SejongAuthError && error.code === code);

test('portalLoginResultMatchesPortalScreen', () => {
  for (const [resultValue, expectedCode] of portalLoginCodeByResult) {
    const body = portalLoginBody(resultValue);
    if (expectedCode === null) ensurePortalLoginAccepted(body);
    else throwsWithCode(() => ensurePortalLoginAccepted(body), expectedCode);
  }
});

test('sharedAnswerCasesForTablesAndSisJson', () => {
  const cases = JSON.parse(readFixture('answer_cases.json'));
  assert.deepEqual(parseClassicReading(cases.emptyCell.html).examRecords, cases.emptyCell.examRecords);
  for (const body of cases.sisWithoutUserInfo.bodies) {
    assert.throws(() => parseSisUserInfo(body), (error) => error.code === cases.sisWithoutUserInfo.error);
  }
});
