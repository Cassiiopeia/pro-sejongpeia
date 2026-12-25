package kr.suhsaechan.sejongpeia.auth.model;

import java.nio.charset.StandardCharsets;

/** 학생 세션 요청 응답: 상태 코드와 본문 */
public record SejongSessionResponse(int status, byte[] body) {

  /** 본문 > UTF-8 문자열 */
  public String text() {
    return new String(body, StandardCharsets.UTF_8);
  }

  /** 본문 제외 (개인정보 출력 방지) */
  @Override
  public String toString() {
    return "SejongSessionResponse[status=" + status + ", bodyLength=" + body.length + "]";
  }
}
