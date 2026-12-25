package kr.suhsaechan.sejongpeia.publicdata;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Clock;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/**
 * 공개 데이터 15종: fixture 주입 가짜 HTTP 결과 == expected_public_data.json, 민감 필드 제외, 동시 호출 합치기, 실패 격리
 */
class SejongPublicDataTest {

  private static final Path FIXTURE_DIRECTORY = Path.of("..", "spec", "fixtures", "public_data");
  private static final Duration CACHE_TIME_TO_LIVE = Duration.ofSeconds(100);

  private final ObjectMapper snakeCaseMapper = new ObjectMapper().setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE);
  private final ObjectMapper plainMapper = new ObjectMapper();

  private JsonNode expected;
  private FakeCaller caller;
  private SejongPublicData publicData;

  /** 가짜 HTTP: URL 에 따라 fixture 응답, 호출 횟수 기록 */
  private static class FakeCaller implements PublicDataHttpCaller {
    final AtomicInteger callCount = new AtomicInteger();
    volatile String bodyOverride;
    volatile CountDownLatch holdLatch;

    @Override
    public PublicDataHttpResponse call(PublicDataRequest request) throws IOException {
      callCount.incrementAndGet();
      if (holdLatch != null) {
        try {
          holdLatch.await(5, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
          Thread.currentThread().interrupt();
        }
      }
      String body = bodyOverride != null ? bodyOverride : fixtureBodyOf(request);
      return new PublicDataHttpResponse(200, body);
    }
  }

  @Test
  void 학교_숫자_글자는_세_언어가_같게_읽는다() {
    String[] texts = {"12abc", "1e3", "Infinity", "1e10", "NaN", " 12.9 "};
    int[] counts = {0, 1000, 0, 0, 0, 12};
    double[] decimals = {0, 1000, 0, 1e10, 0, 12.9};
    for (int index = 0; index < texts.length; index++) {
      JsonNode row = plainMapper.createObjectNode().put("value", texts[index]);
      assertEquals(counts[index], PublicDataRowReader.integer(row, "value"), texts[index]);
      assertEquals(decimals[index], PublicDataRowReader.decimal(row, "value"), texts[index]);
    }
  }

  @BeforeEach
  void setUp() throws Exception {
    expected = plainMapper.readTree(readFixture("expected_public_data.json"));
    caller = new FakeCaller();
    publicData = new SejongPublicData(caller, Clock.systemUTC(), CACHE_TIME_TO_LIVE);
  }

  @Test
  void every_source_matches_expected() {
    assertMatches("organization_categories", publicData.organizationCategories());
    assertMatches("terms", publicData.terms("20"));
    assertMatches("departments", publicData.departments("20", "2099", "20"));
    assertMatches("course_types", publicData.courseTypes());
    assertMatches("selective_domains", publicData.selectiveDomains());
    assertMatches("lectures", publicData.lectures("20", "2099", "20", "9101", "", ""));
    assertMatches("curriculum_courses", publicData.curriculumCourses("9101", "900001"));
    assertMatches("calendar", publicData.calendar("2099-10-01", "2099-10-31"));
    assertMatches("graduate_calendar", publicData.graduateCalendar("graduate", 2099, 10));
    assertMatches("dormitory_menu", publicData.dormitoryMenu());
    assertMatches("dormitory_notices", publicData.dormitoryNotices());
    assertMatches("cafeteria_menu", publicData.cafeteriaMenu("1"));
    assertMatches("cafeteria_places", publicData.cafeteriaPlaces());
    assertMatches("campus_places", publicData.campusPlaces());
    assertMatches("extracurricular_events", publicData.extracurricularEvents("2099-10-01", "2099-10-31"));
  }

  @Test
  void extra_never_contains_deny_listed_fields() throws Exception {
    String json = snakeCaseMapper.writeValueAsString(publicData.organizationCategories())
        + snakeCaseMapper.writeValueAsString(publicData.dormitoryNotices());
    for (String denied : List.of("CD_ALIAS", "regname", "regid", "STACK_TRACE", "가상담당자")) {
      assertFalse(json.contains(denied), denied);
    }
  }

  // ---- 캐시

  @Test
  void concurrent_calls_with_same_arguments_share_one_request() throws Exception {
    caller.holdLatch = new CountDownLatch(1);
    ExecutorService executor = Executors.newFixedThreadPool(4);
    try {
      List<Future<?>> futures = new ArrayList<>();
      for (int index = 0; index < 4; index++) {
        futures.add(executor.submit(() -> publicData.courseTypes()));
      }
      Thread.sleep(300);
      caller.holdLatch.countDown();
      for (Future<?> future : futures) {
        assertEquals(1, ((List<?>) future.get(5, TimeUnit.SECONDS)).size());
      }
      assertEquals(1, caller.callCount.get());
    } finally {
      executor.shutdownNow();
    }
  }

  // ---- 실패 격리

  @Test
  void upstream_failures_return_empty_values_without_exception() {
    String[] failingBodies = {"not json", "{\"unexpected\":[]}", "{\"_SUBMIT_ERROR_\":{\"STACK_TRACE\":\"secret\"}}", "[]", ""};
    for (String body : failingBodies) {
      caller.bodyOverride = body;
      assertEquals(0, new SejongPublicData(caller, Clock.systemUTC(), CACHE_TIME_TO_LIVE).courseTypes().size(), body);
      assertEquals(0, new SejongPublicData(caller, Clock.systemUTC(), CACHE_TIME_TO_LIVE).dormitoryMenu().size(), body);
    }
  }

  // ---- 헬퍼

  private void assertMatches(String expectedKey, Object actual) {
    assertEquals(expected.get(expectedKey), snakeCaseMapper.valueToTree(actual), expectedKey);
  }

  private static String readFixture(String fileName) throws IOException {
    return Files.readString(FIXTURE_DIRECTORY.resolve(fileName), StandardCharsets.UTF_8);
  }

  private static String fixtureBodyOf(PublicDataRequest request) throws IOException {
    String url = request.getUrl();
    if (url.endsWith("doOnload.do")) {
      return readFixture("reference_onload.json");
    } else if (url.endsWith("doYearsmtlist.do")) {
      return readFixture("reference_terms.json");
    } else if (url.endsWith("doLesndeptgroup.do")) {
      return readFixture("reference_departments.json");
    } else if (url.endsWith("doList.do")) {
      return readFixture("lectures.json");
    } else if (url.contains("getCurriculumOneKor.do")) {
      return readFixture("curriculum_course.json");
    } else if (url.contains("academic-calendar.do")) {
      return readFixture("calendar.json");
    } else if (url.contains("calendar-graduate")) {
      return readFixture("graduate_calendar.json");
    } else if (url.contains("indexFoodList.do")) {
      return readFixture("dormitory_menu.json");
    } else if (url.contains("getBbsList.do")) {
      return readFixture("dormitory_notices.json");
    } else if (url.contains("cafeteria-info.do")) {
      return readFixture("cafeteria.json");
    } else if (url.contains("campus-map.do")) {
      return readFixture("campus_places.json");
    } else if (url.contains("getEvents")) {
      return readFixture("extracurricular_events.json");
    }
    throw new IOException("unexpected url " + url);
  }
}
