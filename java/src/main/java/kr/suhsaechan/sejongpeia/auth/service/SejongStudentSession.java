package kr.suhsaechan.sejongpeia.auth.service;

import java.util.List;
import java.util.Map;
import kr.suhsaechan.sejongpeia.auth.client.SejongPortalSession;
import kr.suhsaechan.sejongpeia.auth.model.SejongAuthResult;
import kr.suhsaechan.sejongpeia.auth.model.SejongDhcAuthResult;
import kr.suhsaechan.sejongpeia.auth.model.SejongSessionResponse;
import kr.suhsaechan.sejongpeia.auth.model.SejongSisAuthResult;
import kr.suhsaechan.sejongpeia.auth.model.SisBusinessPeriod;

/**
 * 로그인된 학생 1명의 세션: 포털 로그인 1회를 검증 메서드와 호출자 요청이 함께 사용
 * 비밀번호 보관 안 함, 저장·스레드 공유 금지
 */
public final class SejongStudentSession {

  private final SuhSejongAuthEngine engine;
  private final SejongPortalSession session;

  SejongStudentSession(SuhSejongAuthEngine engine, SejongPortalSession session) {
    this.engine = engine;
    this.session = session;
  }

  /** 통합 인증 (추가 로그인 없음) */
  public SejongAuthResult authenticate() {
    return authenticate(false, false);
  }

  /** 통합 인증 (원문·extra 선택) */
  public SejongAuthResult authenticate(boolean shouldIncludeRaw, boolean shouldIncludeExtra) {
    return engine.authenticateWithSession(session, shouldIncludeRaw, shouldIncludeExtra);
  }

  /** DHC 인증: 학생 정보 + 고전독서 */
  public SejongDhcAuthResult authenticateWithDHC() {
    return authenticateWithDHC(false);
  }

  /** DHC 인증 (원본 HTML 선택) */
  public SejongDhcAuthResult authenticateWithDHC(boolean shouldIncludeRaw) {
    return engine.dhcWithSession(session, shouldIncludeRaw);
  }

  /** SIS 인증: 학생 정보 + 연락처 */
  public SejongSisAuthResult authenticateWithSIS() {
    return authenticateWithSIS(false, false);
  }

  /** SIS 인증 (원문·extra 선택) */
  public SejongSisAuthResult authenticateWithSIS(boolean shouldIncludeRaw, boolean shouldIncludeExtra) {
    return engine.sisWithSession(session, shouldIncludeRaw, shouldIncludeExtra);
  }

  /** SIS 학사 업무 기간 (month 비우면 연간 전체) */
  public List<SisBusinessPeriod> fetchSisBusinessPeriods(String year, String month) {
    String[] filter = engine.validateBusinessPeriodFilter(year, month);
    return engine.businessPeriodsWithSession(session, filter[0], filter[1]);
  }

  /** sjpt SSO > initUserInfo 원문 JSON (세션 값 포함, 로그 금지) */
  public String signOnSis() {
    return engine.sisJsonWithSession(session);
  }

  /** 로그인 쿠키로 학교 주소에 요청 1건 (재시도 없음, 4xx·5xx 도 응답으로 반환) */
  public SejongSessionResponse request(String method, String url, byte[] body, Map<String, String> headers) {
    return session.request(method, url, body, headers);
  }
}
