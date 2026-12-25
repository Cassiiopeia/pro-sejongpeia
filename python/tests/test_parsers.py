"""spec/fixtures 파싱 결과 == 기대값 (Java, Node 와 같은 기준)"""

import json
import re

import pytest
from conftest import read_expected, read_fixture

from sejongpeia.common.errors import SejongAuthError
from sejongpeia.auth.parsers import ensure_portal_login_accepted, parse_classic_reading, parse_sis_user_info, parse_student_info


def to_snake_case(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def snake_case_keys(value):
    if isinstance(value, dict):
        # extra 의 키는 학교 원문 키라 변환하지 않음
        return {to_snake_case(key): (item if key == "extra" else snake_case_keys(item)) for key, item in value.items()}
    if isinstance(value, list):
        return [snake_case_keys(item) for item in value]
    return value


def test_parse_dhc_fixture(dhc_html):
    expected = snake_case_keys(read_expected("expected_dhc.json"))

    assert parse_student_info(dhc_html).to_dict() == expected["student_info"]
    assert parse_classic_reading(dhc_html).to_dict() == expected["classic_reading"]


def test_parse_sis_fixture(sis_json):
    expected = snake_case_keys(read_expected("expected_sis.json"))

    assert parse_sis_user_info(sis_json).to_dict() == expected


def test_sis_school_codes_prefer_department_code_and_never_expose_sensitive_fields(sis_json):
    root = json.loads(sis_json)
    root["dm_UserInfoGam"]["DEPT_NO"] = "OTHER"
    assert parse_sis_user_info(json.dumps(root)).department_code == "1234567"

    del root["dm_UserInfoSch"]["DEPT_CD"]
    user_info = parse_sis_user_info(json.dumps(root))
    assert user_info.department_code == "OTHER"
    extra_keys = " ".join(user_info.extra)
    for excluded in ("RUNNING", "IP", "PWD_YN", "ID_YN", "PASS_VALID", "VALID_FLAG", "CD_ALIAS", "RESI", "ADDR", "BANK"):
        assert excluded not in extra_keys
    sensitive_values = {"synthetic-session-value", "203.0.113.1", "synthetic staff name", "000000-0000000"}
    assert sensitive_values.isdisjoint(user_info.extra.values())


# 포털 로그인 판정값 > 에러 코드 (포털 화면과 같은 분기, spec/fixtures/expected_portal_login.json)
PORTAL_LOGIN_CODE_BY_RESULT = {key: value for key, value in read_expected("expected_portal_login.json").items() if not key.startswith("_")}


def portal_login_body(result_value: str) -> str:
    return read_fixture("portal_login_erridpwd.html").replace("var result = 'erridpwd'", f"var result = '{result_value}'")


@pytest.mark.parametrize("result_value,expected_code", sorted(PORTAL_LOGIN_CODE_BY_RESULT.items()))
def test_portal_login_result_matches_portal_screen(result_value, expected_code):
    body = portal_login_body(result_value)
    if expected_code is None:
        ensure_portal_login_accepted(body)
        return
    with pytest.raises(SejongAuthError) as error:
        ensure_portal_login_accepted(body)
    assert error.value.code.value == expected_code


def test_shared_answer_cases_for_tables_and_sis_json():
    cases = read_expected("answer_cases.json")
    records = parse_classic_reading(cases["emptyCell"]["html"]).to_dict()["exam_records"]
    assert records == snake_case_keys(cases["emptyCell"]["examRecords"])
    for body in cases["sisWithoutUserInfo"]["bodies"]:
        with pytest.raises(SejongAuthError) as error:
            parse_sis_user_info(body)
        assert error.value.code == cases["sisWithoutUserInfo"]["error"]
