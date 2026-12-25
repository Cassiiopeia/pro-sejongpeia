// 학생 세션: 포털 로그인 1회를 검증 메서드와 호출자 요청이 함께 사용
import { ErrorCode, SejongAuthError } from '../common/errors.js';
import type { HttpResponse, RequestOptions } from '../common/transport.js';
import type { RawOption, SejongAuthResult, SejongDhcAuthResult, SejongSisAuthResult, SisBusinessPeriod } from './models.js';

const SCHOOL_DOMAIN = 'sejong.ac.kr';

/** @internal 클라이언트가 세션을 묶어 넘기는 동작 */
export interface StudentSessionActions {
  authenticate(options: RawOption): Promise<SejongAuthResult>;
  authenticateDhc(options: RawOption): Promise<SejongDhcAuthResult>;
  authenticateSis(options: RawOption): Promise<SejongSisAuthResult>;
  fetchSisBusinessPeriods(query: { year: number | string; month?: number | string }): Promise<SisBusinessPeriod[]>;
  signOnSis(): Promise<string>;
  request(method: string, url: string, options?: RequestOptions): Promise<HttpResponse>;
}

/** https 이고 학교 도메인인 주소만 통과 (세션 쿠키를 쓰는 요청) */
function ensureSchoolUrl(url: string): void {
  let parsed: URL | undefined;
  try {
    parsed = new URL(url);
  } catch {
    parsed = undefined;
  }
  const host = parsed?.hostname ?? '';
  const isSchoolHost = host === SCHOOL_DOMAIN || host.endsWith(`.${SCHOOL_DOMAIN}`);
  if (parsed?.protocol !== 'https:' || !isSchoolHost || parsed.username || parsed.password) {
    throw new SejongAuthError(ErrorCode.INVALID_INPUT, 'Only https URLs on sejong.ac.kr are allowed');
  }
}

/** 로그인된 학생 1명의 세션 (비밀번호 보관 안 함, 저장·공유 금지) */
export class SejongStudentSession {
  readonly #actions: StudentSessionActions;

  /** @internal */
  constructor(actions: StudentSessionActions) {
    this.#actions = actions;
  }

  /** 통합 인증 (추가 로그인 없음) */
  authenticate(options: RawOption = {}): Promise<SejongAuthResult> {
    return this.#actions.authenticate(options);
  }

  /** DHC 인증: 학생 정보 + 고전독서 */
  authenticateDhc(options: RawOption = {}): Promise<SejongDhcAuthResult> {
    return this.#actions.authenticateDhc(options);
  }

  /** SIS 인증: 학생 정보 + 연락처 */
  authenticateSis(options: RawOption = {}): Promise<SejongSisAuthResult> {
    return this.#actions.authenticateSis(options);
  }

  /** SIS 학사 업무 기간 */
  fetchSisBusinessPeriods(query: { year: number | string; month?: number | string }): Promise<SisBusinessPeriod[]> {
    return this.#actions.fetchSisBusinessPeriods(query);
  }

  /** sjpt SSO > initUserInfo 원문 JSON (세션 값 포함, 로그 금지) */
  signOnSis(): Promise<string> {
    return this.#actions.signOnSis();
  }

  /** 로그인 쿠키로 학교 주소에 요청 1건 (재시도 없음, 4xx·5xx 도 응답으로 반환) */
  async request(method: string, url: string, options?: RequestOptions): Promise<HttpResponse> {
    ensureSchoolUrl(url);
    return this.#actions.request(method.toUpperCase(), url, options);
  }
}
