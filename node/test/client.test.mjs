// 클라이언트 흐름: 계정 잠금·비밀번호 노출 방지, 통합 인증 결과 (네트워크 없음)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ErrorCode, SejongAuthClient, SejongAuthError } from '../dist/esm/index.js';
import { CLASSIC_SSO, CLASSIC_STATUS, LOGIN, SIS_SSO, SIS_USER_INFO, fakeSessionFactory, ok, readFixture, status } from './helpers.mjs';

const dhcHtml = readFixture('dhc_status.html');
const sisJson = readFixture('sis_user_info.json');

function clientWith(responsesByUrlPrefix, options = {}) {
  const { factory, sessions } = fakeSessionFactory(responsesByUrlPrefix);
  return { client: new SejongAuthClient({ ...options, _sessionFactory: factory }), sessions };
}

async function rejectsWithCode(promise, code) {
  await assert.rejects(promise, (error) => error instanceof SejongAuthError && error.code === code);
}

test('integratedSisFailureReturnsDhcWithNullContacts', async () => {
  const { client } = clientWith({
    [LOGIN]: [ok()], [CLASSIC_SSO]: [ok()], [CLASSIC_STATUS]: [ok(dhcHtml)], [SIS_SSO]: [ok()], [SIS_USER_INFO]: [status(500)],
  });
  const result = await client.authenticate('21011234', 'pw');
  assert.equal(result.success, true);
  assert.equal(result.name, '홍길동');
  assert.deepEqual([result.email, result.phoneNumber, result.englishName, result.userCategory], [null, null, null, null]);
  // 코드 필드도 키 누락이 아니라 null (Java·Python 과 동일)
  assert.deepEqual([result.departmentCode, result.roleCode, result.extra], [null, null, null]);
});

test('integratedSuccessMergesDhcAndSis', async () => {
  const { client, sessions } = clientWith({
    [LOGIN]: [ok()], [CLASSIC_SSO]: [ok()], [CLASSIC_STATUS]: [ok(dhcHtml)], [SIS_SSO]: [ok()], [SIS_USER_INFO]: [ok(sisJson)],
  });
  const result = await client.authenticate('21011234', 'pw');
  // 포털 로그인 1회, 세션 1개로 DHC·SIS 모두 조회
  assert.equal(sessions.length, 1);
  assert.equal(sessions[0].requestedUrls.filter((url) => url === LOGIN).length, 1);
  assert.equal(result.grade, '3');
  assert.equal(result.classicReading.certifications[2].area, '동·서양의 문학 (3권)');
  assert.equal(result.phoneNumber, '010-1234-5678');
  assert.equal(result.userCategory, '학부생');
  assert.equal(result.classicReading.completedSemesters, '6 학기');
  assert.equal(result.classicReading.certificationStatus, '아니오');
  assert.ok(result.authenticatedAt instanceof Date);
});

test('errorMessageNeverContainsPassword', async () => {
  const { client } = clientWith({ [LOGIN]: [new Error('socket hang up')] });
  await assert.rejects(client.authenticateDhc('21011234', 'secret-password-value'), (error) =>
    error.code === ErrorCode.CONNECTION_FAILED && !String(error.message).includes('secret-password-value'));
});

test('wrongPasswordLoginResultStopsBeforeSso', async () => {
  // 포털 판정 erridpwd > SSO·데이터 요청 없이 즉시 실패 (불필요한 요청 0)
  const { client, sessions } = clientWith({ [LOGIN]: [ok(readFixture('portal_login_erridpwd.html'))] });
  await rejectsWithCode(client.authenticate('21011234', 'wrong'), ErrorCode.AUTHENTICATION_FAILED);
  assert.deepEqual(sessions[0].requestedUrls, [LOGIN]);
});

test('lockedAccountRaisesAccountLockedWithoutRetry', async () => {
  const lockedBody = readFixture('portal_login_erridpwd.html').replace("'erridpwd'", "'pwdNeedChg'");
  const { client, sessions } = clientWith({ [LOGIN]: [ok(lockedBody)] });
  await rejectsWithCode(client.authenticateSis('21011234', 'pw'), ErrorCode.ACCOUNT_LOCKED);
  assert.deepEqual(sessions[0].requestedUrls, [LOGIN]);
});

test('openSessionLogsInOnceForVerificationAndOwnRequest', async () => {
  const { client, sessions } = clientWith({
    [LOGIN]: [ok()], [CLASSIC_SSO]: [ok()], [CLASSIC_STATUS]: [ok(dhcHtml)], [SIS_SSO]: [ok()], [SIS_USER_INFO]: [ok(sisJson)],
    'https://sjpt.sejong.ac.kr/own': [ok('mine')],
  });
  const session = await client.openSession('21011234', 'pw');
  assert.equal((await session.authenticateDhc()).name, '홍길동');
  assert.equal((await session.authenticateSis()).phoneNumber, '010-1234-5678');
  assert.equal(await session.signOnSis(), sisJson);
  assert.equal((await session.request('get', 'https://sjpt.sejong.ac.kr/own')).body.toString('utf8'), 'mine');
  assert.equal(sessions.length, 1);
  assert.equal(sessions[0].requestedUrls.filter((url) => url === LOGIN).length, 1);
});

test('sessionRequestRejectsAddressesOutsideTheSchool', async () => {
  const { client, sessions } = clientWith({ [LOGIN]: [ok()] });
  const session = await client.openSession('21011234', 'pw');
  for (const url of ['http://sjpt.sejong.ac.kr/own', 'https://evil.example/own', 'https://sejong.ac.kr.evil.example/',
    'https://sjpt.sejong.ac.kr@evil.example/']) {
    await rejectsWithCode(session.request('GET', url), ErrorCode.INVALID_INPUT);
  }
  assert.deepEqual(sessions[0].requestedUrls, [LOGIN]);
});

test('sharedAnswerCasesForEmptyBody', async () => {
  const cases = JSON.parse(readFixture('answer_cases.json'));
  const { client } = clientWith({ [LOGIN]: [ok()], [CLASSIC_SSO]: [ok()], [CLASSIC_STATUS]: [ok('')] });
  await rejectsWithCode(client.authenticateDhc('21011234', 'pw'), cases.emptyBody.error);
});
