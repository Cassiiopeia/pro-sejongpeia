package kr.suhsaechan.sejongpeia.auth.client;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.atomic.AtomicInteger;
import kr.suhsaechan.sejongpeia.auth.model.SejongAuthResult;
import kr.suhsaechan.sejongpeia.auth.parser.SejongClassicReadingParser;
import kr.suhsaechan.sejongpeia.auth.parser.SejongSisParser;
import kr.suhsaechan.sejongpeia.auth.parser.SejongStudentInfoParser;
import kr.suhsaechan.sejongpeia.auth.service.SejongStudentSession;
import kr.suhsaechan.sejongpeia.auth.service.SuhSejongAuthEngine;
import kr.suhsaechan.sejongpeia.common.config.SejongAuthProperties;
import kr.suhsaechan.sejongpeia.common.exception.SejongAuthErrorCode;
import kr.suhsaechan.sejongpeia.common.exception.SejongAuthException;
import okhttp3.MediaType;
import okhttp3.OkHttpClient;
import okhttp3.Protocol;
import okhttp3.Response;
import okhttp3.ResponseBody;
import org.junit.jupiter.api.Test;

/**
 * 통합 인증: 포털 로그인 1회로 DHC·SIS 조회, SIS 실패 시 연락처만 null (spec/fixtures 응답, 네트워크 없음)
 */
class IntegratedSingleLoginTest {

  private static final Path FIXTURES = Path.of("..", "spec", "fixtures");
  private static final MediaType HTML = MediaType.get("text/html; charset=UTF-8");

  private final AtomicInteger portalLoginCount = new AtomicInteger();
  private final AtomicInteger portalMainCount = new AtomicInteger();

  // 포털 메인 응답 모양 (정상 / 호출 실패 4종 / 내 정보 영역 없음)
  private enum PortalMainCase { NORMAL, TIMEOUT, HTTP_500, EMPTY_BODY, LOGIN_PAGE, NO_MY_INFO }

  @Test
  void 통합인증은_포털에_한번만_로그인하고_연락처까지_채운다() throws Exception {
    SejongAuthResult result = createEngine(200).authenticate("21011234", "password");

    JsonNode expectedSis = new ObjectMapper().readTree(readFixture("expected_sis.json"));
    assertEquals(1, portalLoginCount.get());
    assertEquals("21011234", result.getStudentId());
    assertEquals(expectedSis.get("email").asText(), result.getEmail());
    assertEquals(expectedSis.get("phoneNumber").asText(), result.getPhoneNumber());
    assertEquals(expectedSis.get("englishName").asText(), result.getEnglishName());
    assertEquals(expectedSis.get("userCategory").asText(), result.getUserCategory());
    assertEquals("공과대학", result.getParentUnitName());
    assertEquals(1, portalMainCount.get());
  }

  @Test
  void SIS가_실패해도_DHC_결과를_돌려주고_연락처는_null() throws Exception {
    SejongAuthResult result = createEngine(500).authenticate("21011234", "password");

    assertEquals(1, portalLoginCount.get());
    assertEquals("21011234", result.getStudentId());
    assertNull(result.getEmail());
    assertNull(result.getPhoneNumber());
    assertNull(result.getUserCategory());
  }

  @Test
  void 세션_하나로_검증과_직접요청을_해도_로그인은_한번() throws Exception {
    SejongStudentSession session = createEngine(200).openSession("21011234", "password");

    assertEquals("21011234", session.authenticateWithDHC().getStudentId());
    assertEquals("21011234", session.authenticateWithSIS().getStudentId());
    assertEquals(readFixture("sis_user_info.json"), session.signOnSis());
    assertEquals(200, session.request("GET", "https://sjpt.sejong.ac.kr/own", null, null).status());
    assertEquals(1, portalLoginCount.get());
  }

  @Test
  void 세션_요청은_학교_https_주소만_받는다() throws Exception {
    SejongStudentSession session = createEngine(200).openSession("21011234", "password");

    for (String url : new String[] {"http://sjpt.sejong.ac.kr/own", "https://evil.example/own",
        "https://sejong.ac.kr.evil.example/", "https://sjpt.sejong.ac.kr@evil.example/"}) {
      SejongAuthException error = assertThrows(SejongAuthException.class, () -> session.request("GET", url, null, null));
      assertEquals(SejongAuthErrorCode.INVALID_INPUT, error.getErrorCode());
    }
  }

  // 가짜 포털: 로그인 OK > classic SSO·고전독서 페이지 > sjpt SSO·initUserInfo (sisStatusCode)
  private SuhSejongAuthEngine createEngine(int sisStatusCode) throws Exception {
    return createEngine(sisStatusCode, PortalMainCase.NORMAL);
  }

  private SuhSejongAuthEngine createEngine(int sisStatusCode, PortalMainCase portalMainCase) throws Exception {
    String loginOkHtml = readFixture("portal_login_ok.html");
    String dhcHtml = readFixture("dhc_status.html");
    String sisJson = readFixture("sis_user_info.json");
    String portalMainHtml = readFixture("portal_main.html");
    OkHttpClient fakePortalClient = new OkHttpClient.Builder()
        .addInterceptor(chain -> {
          String url = chain.request().url().toString();
          String body = "";
          int code = 200;
          if (url.contains("login_action.jsp")) {
            portalLoginCount.incrementAndGet();
            body = loginOkHtml;
          } else if (url.contains("reading/status.do")) {
            body = dhcHtml;
          } else if (url.contains("initUserInfo.do")) {
            code = sisStatusCode;
            body = sisJson;
          } else if (url.contains("user/index.do")) {
            portalMainCount.incrementAndGet();
            switch (portalMainCase) {
              case TIMEOUT -> throw new SocketTimeoutException("timeout");
              case HTTP_500 -> code = 500;
              case EMPTY_BODY -> body = "";
              case LOGIN_PAGE -> body = "<html><form action='/jsp/login/login_action.jsp'>통합 로그인</form></html>";
              case NO_MY_INFO -> body = "<html><body>교직원 화면</body></html>";
              default -> body = portalMainHtml;
            }
          }
          return new Response.Builder().request(chain.request()).protocol(Protocol.HTTP_1_1)
              .code(code).message("fake").body(ResponseBody.create(body, HTML)).build();
        })
        .build();

    SejongAuthProperties properties = new SejongAuthProperties();
    return new SuhSejongAuthEngine(new SejongPortalClient(properties, fakePortalClient), new SejongStudentInfoParser(),
        new SejongClassicReadingParser(), new SejongSisClient(properties, fakePortalClient), new SejongSisParser());
  }

  private String readFixture(String fileName) throws Exception {
    return Files.readString(FIXTURES.resolve(fileName), StandardCharsets.UTF_8);
  }
}
