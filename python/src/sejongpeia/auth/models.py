"""결과 모델: Java 결과 클래스와 같은 필드 (snake_case, spec/RESULT_SCHEMA.md)"""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ClassicCertification:
    area: str
    required_count: str
    certified_count: str


@dataclass(frozen=True)
class ClassicExamRecord:
    semester: str
    area: str
    book_title: str
    exam_date: str
    score: str
    pass_status: str


@dataclass(frozen=True)
class ClassicSubjectRecord:
    semester: str
    subject_name: str
    area: str
    book_title: str
    completion: str


@dataclass(frozen=True)
class ClassicContestRecord:
    semester: str
    contest_name: str
    area: str
    book_title: str


@dataclass(frozen=True)
class SejongClassicReading:
    """고전독서 인증 현황: 영역별 인증, 시험, 과목 대체, 대회, 교과연계, 이수·인증 학기, 인증여부"""

    certifications: List[ClassicCertification] = field(default_factory=list)
    exam_records: List[ClassicExamRecord] = field(default_factory=list)
    subject_substitutions: List[ClassicSubjectRecord] = field(default_factory=list)
    contest_records: List[ClassicContestRecord] = field(default_factory=list)
    curriculum_records: List[ClassicSubjectRecord] = field(default_factory=list)
    # 사용자 정보 표 원문 (예: "8 학기", "6 학기", 대체이수 사유가 붙는 자유 텍스트), 없으면 빈 문자열
    completed_semesters: str = ""
    certified_semesters: str = ""
    certification_status: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SejongStudentInfo:
    """DHC 사용자 정보 표: 학과, 학번, 이름, 학년, 학적 상태 (없으면 빈 문자열)"""

    major: str
    student_id: str = field(repr=False)
    name: str = field(repr=False)
    grade: str
    status: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SejongSisUserInfo:
    """SIS initUserInfo: 학번, 이름, 학과, 이메일, 전화번호, 영문 이름, 사용자 구분"""

    student_id: str = field(repr=False)
    name: str = field(repr=False)
    major: str
    email: str = field(repr=False)
    phone_number: str = field(repr=False)
    english_name: str = field(repr=False)
    user_category: str
    # 학교 제공 코드·구분 원문 (없으면 빈 문자열, 이름 매핑·값 목록 없음)
    department_code: str = field(default="", repr=False)
    organization_classification_code: str = field(default="", repr=False)
    enrollment_status_code: str = field(default="", repr=False)
    user_classification_code: str = field(default="", repr=False)
    user_classification_large_code: str = field(default="", repr=False)
    user_classification_middle_code: str = field(default="", repr=False)
    role_code: str = field(default="", repr=False)
    role_name: str = field(default="", repr=False)
    menu_system_id: str = field(default="", repr=False)
    menu_system_name: str = field(default="", repr=False)
    locale: str = field(default="", repr=False)
    # 이름 붙이지 않은 나머지 학교 제공 필드 {"데이터셋.필드": 원문}, 민감 키 제외
    extra: Dict[str, str] = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SisBusinessPeriod:
    """SIS 학사일정조회 1행 (학사 업무별 허용 기간): 학교 원문, 없으면 빈 문자열, extra 는 이름 붙이지 않은 나머지 필드"""

    period: str  # PERIOD, 예: "2026-03-01 ∼ 2026-03-15"
    start_date: str  # START_DT, yyyyMMdd
    end_date: str  # TO_DT, yyyyMMdd
    schedule_name: str  # SCHEDULE
    course_group_name: str  # CORS_SCHE_GRP_CD_NM
    target: str  # TARGET_AUTH
    business_name: str  # SYS_NM
    year_semester: str  # YEAR_SMT
    time_text: str  # TMS
    category_code: str  # ORGN_CLSF_CD
    sort_order: str  # PRT_ORD
    extra: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SejongAuthResult:
    """통합 인증 결과 (연락처·영문 이름·사용자 구분은 SIS 실패 시, 상위 소속명은 포털 메인 조회 실패 시 None)"""

    success: bool
    student_id: str = field(repr=False)
    name: str = field(repr=False)
    major: str
    grade: str
    status: str
    classic_reading: SejongClassicReading = field(repr=False)
    email: Optional[str] = field(repr=False)
    phone_number: Optional[str] = field(repr=False)
    english_name: Optional[str] = field(repr=False)
    user_category: Optional[str]
    # 학과의 상위 소속 이름(단과대학 또는 학부): 포털 화면 표기에서 추출한 부가 정보, 학적 구분에 따라 빈 문자열일 수 있음, 인증 판정에 쓰지 말 것
    # 학년도마다 바뀌는 포털 표기 원문, 값 목록으로 분기하지 말 것
    parent_unit_name: Optional[str]
    authenticated_at: datetime
    # SIS 학교 제공 코드·구분 원문 (SIS 조회 실패 시 None, 없으면 빈 문자열), extra 는 include_extra=True 일 때만
    department_code: Optional[str] = field(default=None, repr=False)
    organization_classification_code: Optional[str] = field(default=None, repr=False)
    enrollment_status_code: Optional[str] = field(default=None, repr=False)
    user_classification_code: Optional[str] = field(default=None, repr=False)
    user_classification_large_code: Optional[str] = field(default=None, repr=False)
    user_classification_middle_code: Optional[str] = field(default=None, repr=False)
    role_code: Optional[str] = field(default=None, repr=False)
    role_name: Optional[str] = field(default=None, repr=False)
    menu_system_id: Optional[str] = field(default=None, repr=False)
    menu_system_name: Optional[str] = field(default=None, repr=False)
    locale: Optional[str] = field(default=None, repr=False)
    extra: Optional[Dict[str, str]] = field(default=None, repr=False)
    # include_raw=True 일 때만: DHC 원문 HTML, SIS 원문 JSON (SIS 조회 실패 시 None), 세션값·접속 IP 포함이라 외부 전달 금지
    raw_html: Optional[str] = field(default=None, repr=False)
    raw_json: Optional[str] = field(default=None, repr=False)


@dataclass(frozen=True)
class SejongDhcAuthResult:
    """DHC 인증 결과 (raw_html 은 include_raw=True 일 때만)"""

    success: bool
    student_id: str = field(repr=False)
    name: str = field(repr=False)
    major: str
    grade: str
    status: str
    classic_reading: SejongClassicReading = field(repr=False)
    authenticated_at: datetime
    raw_html: Optional[str] = field(default=None, repr=False)


@dataclass(frozen=True)
class SejongSisAuthResult:
    """SIS 인증 결과 (학년·상태는 SIS 미제공 > 빈 문자열, raw_json 은 include_raw=True 일 때만)"""

    success: bool
    student_id: str = field(repr=False)
    name: str = field(repr=False)
    major: str
    grade: str
    status: str
    email: str = field(repr=False)
    phone_number: str = field(repr=False)
    english_name: str = field(repr=False)
    user_category: str
    authenticated_at: datetime
    raw_json: Optional[str] = field(default=None, repr=False)
    department_code: str = field(default="", repr=False)
    organization_classification_code: str = field(default="", repr=False)
    enrollment_status_code: str = field(default="", repr=False)
    user_classification_code: str = field(default="", repr=False)
    user_classification_large_code: str = field(default="", repr=False)
    user_classification_middle_code: str = field(default="", repr=False)
    role_code: str = field(default="", repr=False)
    role_name: str = field(default="", repr=False)
    menu_system_id: str = field(default="", repr=False)
    menu_system_name: str = field(default="", repr=False)
    locale: str = field(default="", repr=False)
    # include_extra=True 일 때만
    extra: Optional[Dict[str, str]] = field(default=None, repr=False)
