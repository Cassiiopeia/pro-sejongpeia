"""클라이언트 흐름: 계정 잠금·비밀번호 노출 방지, 통합 인증 결과 (네트워크 없음)"""

import http.client
import urllib.request

import pytest
from conftest import FakeSession, ok, read_expected, status

from sejongpeia import ErrorCode, SejongAuthClient, SejongAuthError

LOGIN = "https://portal.sejong.ac.kr/jsp/login/login_action.jsp"
CLASSIC_SSO = "https://classic.sejong.ac.kr/_custom/sejong/sso/sso-return.jsp"
CLASSIC_STATUS = "https://classic.sejong.ac.kr/classic/reading/status.do"
SIS_SSO = "https://sjpt.sejong.ac.kr/main/view/Login/doSsoLogin.do"
SIS_USER_INFO = "https://sjpt.sejong.ac.kr/main/sys/UserInfo/initUserInfo.do"


def client_with(responses_by_url_prefix, **options):
    sessions = []

    def session_factory():
        session = FakeSession(responses_by_url_prefix)
        sessions.append(session)
        return session

    return SejongAuthClient(_session_factory=session_factory, **options), sessions


def test_integrated_sis_failure_returns_dhc_with_null_contacts(dhc_html):
    client, _ = client_with({
        LOGIN: [ok()], CLASSIC_SSO: [ok()], CLASSIC_STATUS: [ok(dhc_html)],
        SIS_SSO: [ok()], SIS_USER_INFO: [status(500)],
    })

    result = client.authenticate("21011234", "pw")

    assert result.success is True
    assert result.name == "홍길동"
    assert result.major == "컴퓨터공학과"
    assert (result.email, result.phone_number, result.english_name, result.user_category) == (None, None, None, None)
    assert (result.department_code, result.role_code, result.extra) == (None, None, None)


def test_integrated_success_merges_dhc_and_sis(dhc_html, sis_json):
    client, sessions = client_with({
        LOGIN: [ok()], CLASSIC_SSO: [ok()], CLASSIC_STATUS: [ok(dhc_html)],
        SIS_SSO: [ok()], SIS_USER_INFO: [ok(sis_json)],
    })

    result = client.authenticate("21011234", "pw")

    # 포털 로그인 1회, 세션 1개로 DHC·SIS 모두 조회
    assert len(sessions) == 1
    assert sessions[0].requested_urls.count(LOGIN) == 1
    assert result.grade == "3"
    assert result.classic_reading.certifications[2].area == "동·서양의 문학 (3권)"
    assert result.phone_number == "010-1234-5678"
    assert result.english_name == "Hong Gildong"
    assert result.user_category == "학부생"
    assert result.classic_reading.completed_semesters == "6 학기"
    assert result.classic_reading.certification_status == "아니오"


def test_error_message_never_contains_password():
    client, _ = client_with({LOGIN: [OSError("connection reset")]})

    with pytest.raises(SejongAuthError) as error:
        client.authenticate_dhc("21011234", "secret-password-value")

    assert error.value.code == ErrorCode.CONNECTION_FAILED
    assert "secret-password-value" not in str(error.value)


def test_wrong_password_login_result_stops_before_sso():
    # 포털 판정 erridpwd > SSO·데이터 요청 없이 즉시 실패 (불필요한 요청 0)
    from conftest import read_fixture
    client, sessions = client_with({LOGIN: [ok(read_fixture("portal_login_erridpwd.html"))]})

    with pytest.raises(SejongAuthError) as error:
        client.authenticate("21011234", "wrong")

    assert error.value.code == ErrorCode.AUTHENTICATION_FAILED
    assert sessions[0].requested_urls == [LOGIN]


def test_locked_account_raises_account_locked_without_retry():
    from conftest import read_fixture
    locked_body = read_fixture("portal_login_erridpwd.html").replace("'erridpwd'", "'pwdNeedChg'")
    client, sessions = client_with({LOGIN: [ok(locked_body)]})

    with pytest.raises(SejongAuthError) as error:
        client.authenticate_sis("21011234", "pw")

    assert error.value.code == ErrorCode.ACCOUNT_LOCKED
    assert sessions[0].requested_urls == [LOGIN]


def test_open_session_logs_in_once_for_verification_and_own_request(dhc_html, sis_json):
    client, sessions = client_with({
        LOGIN: [ok()], CLASSIC_SSO: [ok()], CLASSIC_STATUS: [ok(dhc_html)],
        SIS_SSO: [ok()], SIS_USER_INFO: [ok(sis_json)], "https://sjpt.sejong.ac.kr/own": [ok("mine")],
    })

    session = client.open_session("21011234", "pw")
    assert session.authenticate_dhc().name == "홍길동"
    assert session.authenticate_sis().phone_number == "010-1234-5678"
    assert session.sign_on_sis() == sis_json
    assert session.request("get", "https://sjpt.sejong.ac.kr/own").text() == "mine"

    assert len(sessions) == 1
    assert sessions[0].requested_urls.count(LOGIN) == 1


@pytest.mark.parametrize("url", [
    "http://sjpt.sejong.ac.kr/own", "https://evil.example/own", "https://sejong.ac.kr.evil.example/",
    "https://sjpt.sejong.ac.kr@evil.example/",
])
def test_session_request_rejects_addresses_outside_the_school(url):
    client, sessions = client_with({LOGIN: [ok()]})
    session = client.open_session("21011234", "pw")

    with pytest.raises(SejongAuthError) as error:
        session.request("GET", url)

    assert error.value.code == ErrorCode.INVALID_INPUT
    assert sessions[0].requested_urls == [LOGIN]


def test_shared_answer_cases_for_empty_and_cut_off_responses(monkeypatch):
    cases = read_expected("answer_cases.json")
    client, _ = client_with({LOGIN: [ok()], CLASSIC_SSO: [ok()], CLASSIC_STATUS: [ok("")]})
    with pytest.raises(SejongAuthError) as error:
        client.authenticate_dhc("21011234", "pw")
    assert error.value.code == cases["emptyBody"]["error"]

    def cut_off(self, request, data=None, timeout=None):
        raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", cut_off)
    with pytest.raises(SejongAuthError) as error:
        SejongAuthClient().authenticate_dhc("21011234", "pw")
    assert error.value.code == cases["cutOffResponse"]["error"]


def test_printing_results_shows_no_personal_data(dhc_html, sis_json):
    client, _ = client_with({
        LOGIN: [ok()], CLASSIC_SSO: [ok()], CLASSIC_STATUS: [ok(dhc_html)], SIS_SSO: [ok()], SIS_USER_INFO: [ok(sis_json)],
    })
    results = [client.authenticate("21011234", "pw", include_extra=True), client.authenticate_dhc("21011234", "pw"),
               client.authenticate_sis("21011234", "pw", include_extra=True)]

    for result in results:
        for value in (result.student_id, result.name, getattr(result, "email", None), getattr(result, "phone_number", None),
                      getattr(result, "english_name", None), "classic_reading", "extra"):
            assert not value or value not in repr(result)
