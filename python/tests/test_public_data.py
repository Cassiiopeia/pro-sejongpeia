"""공개 데이터 테스트: fixture 주입 가짜 세션 > expected_public_data.json 비교 (학교 서버 호출 없음)"""

import dataclasses
import json
import threading
import time

import pytest

from sejongpeia import SejongPublicData
from sejongpeia.common.transport import HttpResponse
from sejongpeia.public_data.row_reader import decimal_of, integer_of

from conftest import read_expected, read_fixture

EXPECTED = read_expected("public_data/expected_public_data.json")
SIS_BASE = "https://sjpt.sejong.ac.kr/sch/sch/ext/SueOpenTimeQ/"


class RecordingSession:
    """URL 앞부분 > 응답 또는 예외, 요청(메서드·URL·본문·헤더) 기록"""

    def __init__(self, outcome_by_url_prefix):
        self.outcome_by_url_prefix = outcome_by_url_prefix
        self.requests = []

    def request(self, method, url, *, data=None, headers=None):
        self.requests.append({"method": method, "url": url, "data": data, "headers": headers or {}})
        for prefix, outcome in self.outcome_by_url_prefix.items():
            if url.startswith(prefix):
                if isinstance(outcome, BaseException):
                    raise outcome
                return outcome
        raise AssertionError(f"unexpected request: {method} {url}")


def json_response(text: str, status: int = 200) -> HttpResponse:
    return HttpResponse(status=status, body=text.encode("utf-8"))


def fixture_response(file_name: str) -> HttpResponse:
    return json_response(read_fixture(f"public_data/{file_name}"))


def create_client(outcome_by_url_prefix, clock=None, cache_ttl_seconds=86400):
    session = RecordingSession(outcome_by_url_prefix)
    client = SejongPublicData(cache_ttl_seconds=cache_ttl_seconds, _session_factory=lambda: session, _clock=clock)
    return client, session


def to_plain(value):
    """모델 > dict·list (expected 와 비교)"""
    if isinstance(value, list):
        return [to_plain(item) for item in value]
    return dataclasses.asdict(value)


ALL_SOURCES = {
    SIS_BASE + "doOnload.do": fixture_response("reference_onload.json"),
    SIS_BASE + "doYearsmtlist.do": fixture_response("reference_terms.json"),
    SIS_BASE + "doLesndeptgroup.do": fixture_response("reference_departments.json"),
    SIS_BASE + "doList.do": fixture_response("lectures.json"),
    "https://www.sejong.ac.kr/curriculum/getCurriculumOneKor.do": fixture_response("curriculum_course.json"),
    "https://www.sejong.ac.kr/kor/academics/academic-calendar.do": fixture_response("calendar.json"),
    "https://graduate.sejong.ac.kr/": fixture_response("graduate_calendar.json"),
    "https://happydorm.sejong.ac.kr/food/": fixture_response("dormitory_menu.json"),
    "https://happydorm.sejong.ac.kr/bbs/": fixture_response("dormitory_notices.json"),
    "https://www.sejong.ac.kr/kor/unilife/cafeteria-info.do": fixture_response("cafeteria.json"),
    "https://www.sejong.ac.kr/kor/intro/campus-map.do": fixture_response("campus_places.json"),
    "https://do.sejong.ac.kr/ko/process/schedule/getEvents": fixture_response("extracurricular_events.json"),
}

CALLS = {
    "organization_categories": lambda c: c.organization_categories(),
    "terms": lambda c: c.terms("20"),
    "departments": lambda c: c.departments("20", "2099", "20"),
    "course_types": lambda c: c.course_types(),
    "selective_domains": lambda c: c.selective_domains(),
    "lectures": lambda c: c.lectures("20", "2099", "20", department_code="9101"),
    "curriculum_courses": lambda c: c.curriculum_courses("9101", "900001"),
    "calendar": lambda c: c.calendar("2099-10-01", "2099-11-01"),
    "graduate_calendar": lambda c: c.graduate_calendar("graduate", 2099, 10),
    "dormitory_menu": lambda c: c.dormitory_menu(),
    "dormitory_notices": lambda c: c.dormitory_notices(),
    "cafeteria_menu": lambda c: c.cafeteria_menu("1"),
    "cafeteria_places": lambda c: c.cafeteria_places(),
    "campus_places": lambda c: c.campus_places(),
    "extracurricular_events": lambda c: c.extracurricular_events("2099-10-01", "2099-11-01"),
}


@pytest.mark.parametrize("method_name", sorted(CALLS))
def test_result_matches_expected_fixture(method_name):
    client, _ = create_client(ALL_SOURCES)
    assert to_plain(CALLS[method_name](client)) == EXPECTED[method_name]


def test_extra_never_contains_denylisted_fields():
    client, _ = create_client(ALL_SOURCES)
    forbidden = {"CD_ALIAS1", "CD_ALIAS2", "CD_ALIAS3", "CD_ALIAS1_ENG", "regname", "regid", "STACK_TRACE"}
    for category in client.organization_categories():
        assert not forbidden & set(category.extra)
    assert "가상담당자" not in json.dumps(to_plain(client.organization_categories()), ensure_ascii=False)


def test_concurrent_calls_share_one_request():
    class SlowSession(RecordingSession):
        def request(self, method, url, *, data=None, headers=None):
            time.sleep(0.2)
            return super().request(method, url, data=data, headers=headers)

    session = SlowSession(ALL_SOURCES)
    client = SejongPublicData(_session_factory=lambda: session)
    results = []
    threads = [threading.Thread(target=lambda: results.append(client.course_types())) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(session.requests) == 1
    assert len(results) == 5


# ---- 실패 격리
FAILURES = {
    "connection_error": OSError("refused"),
    "timeout": TimeoutError("slow"),
    "server_error": json_response("{}", status=500),
    "not_json": json_response("<html>maintenance</html>"),
    "submit_error": json_response('{"_SUBMIT_ERROR_": {"ERRTYPE": "X", "STACK_TRACE": "secret internals"}}'),
    "missing_key": json_response('{"unexpected": []}'),
    "wrong_shape": json_response('{"items": "no", "data": 1, "events": null, "root": []}'),
}


@pytest.mark.parametrize("failure_name", sorted(FAILURES))
@pytest.mark.parametrize("method_name", sorted(CALLS))
def test_upstream_failure_returns_empty_value(method_name, failure_name, caplog):
    outcome = FAILURES[failure_name]
    client, _ = create_client({"https://": outcome})
    result = CALLS[method_name](client)
    if method_name == "dormitory_notices":
        assert to_plain(result) == {"total": 0, "pinned": [], "items": []}
    else:
        assert result == []
    assert "secret internals" not in caplog.text


@pytest.mark.parametrize("text, count, decimal", [
    ("12abc", 0, 0.0), ("1e3", 1000, 1000.0), ("Infinity", 0, 0.0), ("1e10", 0, 1e10), ("NaN", 0, 0.0), (" 12.9 ", 12, 12.9),
])
def test_numbers_are_read_the_same_way_in_every_language(text, count, decimal):
    assert (integer_of(text), decimal_of(text)) == (count, decimal)
