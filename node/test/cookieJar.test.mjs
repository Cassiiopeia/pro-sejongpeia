import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CookieJar } from '../dist/esm/common/transport.js';

test('hostOnlyCookieIsNotSentToOtherSubdomain', () => {
  const jar = new CookieJar();
  jar.store(['HOST=y; Path=/'], new URL('https://portal.sejong.ac.kr/'));

  assert.equal(jar.headerFor(new URL('https://portal.sejong.ac.kr/')), 'HOST=y');
  assert.equal(jar.headerFor(new URL('https://sjpt.sejong.ac.kr/')), '');
});

test('domainCookieIsSentAcrossMatchingSubdomains', () => {
  const jar = new CookieJar();
  jar.store(['SSO=x; Domain=.sejong.ac.kr; Path=/'], new URL('https://portal.sejong.ac.kr/'));

  assert.equal(jar.headerFor(new URL('https://portal.sejong.ac.kr/')), 'SSO=x');
  assert.equal(jar.headerFor(new URL('https://sjpt.sejong.ac.kr/')), 'SSO=x');
  assert.equal(jar.headerFor(new URL('https://other.example.com/')), '');
});

test('pathAttributeFiltersRequests', () => {
  const jar = new CookieJar();
  jar.store(['A=1; Path=/main', 'ROOT=2; Path=/'], new URL('https://portal.sejong.ac.kr/'));

  assert.equal(jar.headerFor(new URL('https://portal.sejong.ac.kr/main/x')), 'A=1; ROOT=2');
  assert.equal(jar.headerFor(new URL('https://portal.sejong.ac.kr/other')), 'ROOT=2');
});

test('storingSameCookieReplacesPreviousValue', () => {
  const jar = new CookieJar();
  const url = new URL('https://portal.sejong.ac.kr/');
  jar.store(['SID=first; Path=/'], url);
  jar.store(['SID=second; Path=/'], url);

  assert.equal(jar.headerFor(url), 'SID=second');
});

test('headerWithoutEqualsIsIgnored', () => {
  const jar = new CookieJar();
  const url = new URL('https://portal.sejong.ac.kr/');
  jar.store(['malformed-cookie', '=noname', 'OK=1; Path=/'], url);

  assert.equal(jar.headerFor(url), 'OK=1');
});
