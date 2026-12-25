package kr.suhsaechan.sejongpeia.auth.client;

import java.util.Locale;
import java.util.Map;
import kr.suhsaechan.sejongpeia.auth.model.SejongSessionResponse;
import kr.suhsaechan.sejongpeia.common.exception.SejongAuthErrorCode;
import kr.suhsaechan.sejongpeia.common.exception.SejongAuthException;
import okhttp3.HttpUrl;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;

/**
 * 포털 로그인을 마친 세션 1개 (쿠키 저장소 1개): 고전독서·학사정보시스템 SSO 를 같은 로그인으로 진행
 * 학생 1명·흐름 1개 안에서만 사용 (스레드 간 공유·저장 금지)
 */
public final class SejongPortalSession {

  private static final String SCHOOL_DOMAIN = "sejong.ac.kr";

  private final OkHttpClient sessionClient;

  SejongPortalSession(OkHttpClient sessionClient) {
    this.sessionClient = sessionClient;
  }

  OkHttpClient sessionClient() {
    return sessionClient;
  }

  /** 로그인 쿠키로 학교 주소에 요청 1건 (재시도 없음, 4xx·5xx 도 응답으로 반환) */
  public SejongSessionResponse request(String method, String url, byte[] body, Map<String, String> headers) {
    Request.Builder builder = new Request.Builder().url(schoolUrlOf(url));
    if (headers != null) {
      headers.forEach(builder::header);
    }
    String upperMethod = method.toUpperCase(Locale.ROOT);
    byte[] content = body == null && requiresBody(upperMethod) ? new byte[0] : body;
    builder.method(upperMethod, content == null ? null : RequestBody.create(content));
    return SejongPortalHttpSupport.runPortalStep("session request", () -> {
      try (Response response = sessionClient.newCall(builder.build()).execute()) {
        byte[] received = response.body() == null ? new byte[0] : response.body().bytes();
        return new SejongSessionResponse(response.code(), received);
      }
    });
  }

  private static boolean requiresBody(String method) {
    return method.equals("POST") || method.equals("PUT") || method.equals("PATCH");
  }

  /** https 이고 학교 도메인인 주소만 통과 (세션 쿠키를 쓰는 요청) */
  private static HttpUrl schoolUrlOf(String url) {
    HttpUrl parsed = url == null ? null : HttpUrl.parse(url);
    if (parsed == null || !parsed.isHttps() || !parsed.encodedUsername().isEmpty()
        || !(parsed.host().equals(SCHOOL_DOMAIN) || parsed.host().endsWith("." + SCHOOL_DOMAIN))) {
      throw new SejongAuthException(SejongAuthErrorCode.INVALID_INPUT, "Only https URLs on sejong.ac.kr are allowed");
    }
    return parsed;
  }
}
