package kr.suhsaechan.sejongpeia.auth.parser;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.Path;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * SejongSisParser 단위 테스트
 * - initUserInfo.do API 응답 JSON 파싱 테스트
 */
class SejongSisParserTest {

  private SejongSisParser parser;

  @BeforeEach
  void setUp() {
    parser = new SejongSisParser();
  }

  @Test
  void 학과_코드는_DEPT_CD_우선_없으면_DEPT_NO_이고_민감_필드는_extra에_없다() throws Exception {
    String json = """
        {"dm_UserInfo": {"INTG_USR_NO": "1", "RUNNING_SEJONG": "synthetic-session-value"},
         "dm_UserInfoGam": {"DEPT_NO": "OTHER", "ADDR1": "synthetic address"},
         "dm_UserInfoSch": {"DEPT_CD": "1234567", "GRADE_SCOPE_CD": "S1", "IP": "203.0.113.1", "PWD_YN": "N",
                            "CD_ALIAS1": "synthetic staff name", "RESI_NO": "000000-0000000"}}
        """;

    var fields = parser.parseSchoolFields(json);
    assertEquals("1234567", fields.departmentCode());
    assertEquals(java.util.Map.of("dm_UserInfoSch.GRADE_SCOPE_CD", "S1"), fields.extra());

    assertEquals("OTHER", parser.parseSchoolFields(json.replace("\"DEPT_CD\": \"1234567\", ", "")).departmentCode());

    // 제외 규칙·오류 키 원본: spec/contract.json
    JsonNode sis = new ObjectMapper().readTree(Path.of("..", "spec", "contract.json").toFile()).get("sis");
    assertEquals(sis.get("extraExcludedKeyPattern").asText(), SejongSisParser.EXTRA_EXCLUDED_KEY_PATTERN);
    assertEquals(sis.get("submitErrorKey").asText(), SejongSisParser.SUBMIT_ERROR_KEY);
    assertEquals(sis.get("loggedOutErrorType").asText(), SejongSisParser.LOGGED_OUT_ERROR_TYPE);
  }
}
