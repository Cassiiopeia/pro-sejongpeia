import assert from 'node:assert/strict';
import path, { posix } from 'node:path';
import { test } from 'node:test';
import { toPageUrlPath } from './page-url.mjs';

const BASE_PATH = '/pro-sejongpeia';
// 플랫폼별 dist 폴더 (fileURLToPath 처럼 끝에 구분자 포함)
const PLATFORMS = [
  ['windows', path.win32, 'C:\\repo\\website\\dist\\'],
  ['posix', path.posix, '/repo/website/dist/'],
];

for (const [platformName, pathModule, distDirectory] of PLATFORMS) {
  const toUrl = (...segments) => toPageUrlPath(BASE_PATH, distDirectory, pathModule.join(distDirectory, ...segments), pathModule);

  test(`${platformName}: page URL uses forward slashes`, () => {
    assert.equal(toUrl('index.html'), '/pro-sejongpeia/');
    assert.equal(toUrl('en', 'guides', 'agents', 'index.html'), '/pro-sejongpeia/en/guides/agents/');
    assert.equal(toUrl('404.html'), '/pro-sejongpeia/404.html');
  });

  test(`${platformName}: relative link resolves from the page URL`, () => {
    assert.equal(posix.join(toUrl('en', 'guides', 'index.html'), '../start/'), '/pro-sejongpeia/en/start/');
  });
}
