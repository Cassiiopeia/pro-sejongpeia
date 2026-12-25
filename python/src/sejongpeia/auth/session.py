"""학생 세션: 포털 로그인 1회를 검증 메서드와 호출자 요청이 함께 사용"""

import urllib.parse
from datetime import datetime
from typing import TYPE_CHECKING, Dict, List, Optional, Union

from ..common.errors import ErrorCode, SejongAuthError
from ..common.transport import HttpResponse
from .models import SejongAuthResult, SejongDhcAuthResult, SejongSisAuthResult, SisBusinessPeriod

if TYPE_CHECKING:
    from .client import SejongAuthClient

SCHOOL_DOMAIN = "sejong.ac.kr"


def _ensure_school_url(url: str) -> None:
    """https 이고 학교 도메인인 주소만 통과 (세션 쿠키를 쓰는 요청)"""
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    is_school_host = host == SCHOOL_DOMAIN or host.endswith(f".{SCHOOL_DOMAIN}")
    if parts.scheme != "https" or not is_school_host or "@" in parts.netloc or "\\" in url:
        raise SejongAuthError(ErrorCode.INVALID_INPUT, "Only https URLs on sejong.ac.kr are allowed")


class SejongStudentSession:
    """로그인된 학생 1명의 세션 (비밀번호 보관 안 함, 저장·스레드 공유 금지)"""

    def __init__(self, client: "SejongAuthClient", session):
        self._client = client
        self._session = session

    def authenticate(self, include_raw: bool = False, include_extra: bool = False) -> SejongAuthResult:
        """통합 인증 (추가 로그인 없음)"""
        return self._client._authenticate_with_session(self._session, include_raw, include_extra)

    def authenticate_dhc(self, include_raw: bool = False) -> SejongDhcAuthResult:
        """DHC 인증: 학생 정보 + 고전독서"""
        return self._client._fetch_dhc_with_session(self._session, include_raw)

    def authenticate_sis(self, include_raw: bool = False, include_extra: bool = False) -> SejongSisAuthResult:
        """SIS 인증: 학생 정보 + 연락처"""
        json_text = self._client._fetch_sis_json_with_session(self._session)
        return self._client._sis_result_of(json_text, include_raw, include_extra)

    def fetch_sis_business_periods(self, year: Union[int, str], month: Union[int, str] = "") -> List[SisBusinessPeriod]:
        """SIS 학사 업무 기간"""
        year_text, month_text = self._client._validate_business_period_filter(year, month)
        return self._client._business_periods_with_session(self._session, year_text, month_text)

    def sign_on_sis(self) -> str:
        """sjpt SSO > initUserInfo 원문 JSON (세션 값 포함, 로그 금지)"""
        return self._client._fetch_sis_json_with_session(self._session)

    def request(self, method: str, url: str, data: Optional[bytes] = None,
                headers: Optional[Dict[str, str]] = None) -> HttpResponse:
        """로그인 쿠키로 학교 주소에 요청 1건 (재시도 없음, 4xx·5xx 도 응답으로 반환)"""
        _ensure_school_url(url)
        return self._client._call(self._session, method.upper(), url, data=data, headers=headers)
