# 기여하기

[English](CONTRIBUTING.md) | 한국어

버그 제보, 포털 변경 대응, 문서 개선 모두 환영합니다. 이슈, PR, 커밋 메시지는 영어로 씁니다. 영어가 어려우면 이슈는 한국어로 써도 됩니다.

보안 취약점은 공개 이슈로 올리지 말고 [SECURITY.md](SECURITY.ko.md)의 비공개 신고를 이용해 주세요.

질문과 제안은 이슈 대신 Discussions에, 어디에 무엇을 올릴지는 [SUPPORT.ko.md](SUPPORT.ko.md)를 봐 주세요. 참여자는 [행동 강령](CODE_OF_CONDUCT.ko.md)을 따릅니다. 처음이라면 [`good first issue`](https://github.com/Cassiiopeia/pro-sejongpeia/issues?q=is%3Aopen+label%3A%22good+first+issue%22), 도움이 필요한 이슈는 `help wanted`, 새 학교 정보 출처 제안은 `data-source` 라벨을 찾아보세요.

코딩 에이전트(Claude Code, Cursor, Codex 등)로 작업한다면 에이전트가 [AGENTS.md](AGENTS.md)를 먼저 읽게 하세요. 구조, 의존 규칙, 테스트 명령, 하지 말아야 할 것이 짧게 모여 있습니다.

## 이슈 먼저

- `good first issue`나 `help wanted` 이슈를 맡으려면 댓글에 `/assign`만 한 줄로 적어 주세요. 봇이 담당자로 지정하고(`/unassign`으로 반납), 같은 이슈를 두 사람이 고치지 않게 됩니다. 7일 안에 연결된 PR이 없으면 이슈는 다시 풀립니다.
- 버그: 에러 코드(`SejongAuthException.getErrorCode()`)와 사용한 메서드를 적어 주세요. 학번·비밀번호·개인정보는 절대 올리지 마세요.
- 포털이 바뀌어 인증이 깨졌다면 [데모](https://cassiiopeia.github.io/pro-sejongpeia/#demo)로 먼저 재현 여부를 확인해 주세요.
- 큰 변경은 PR 전에 이슈로 방향을 맞춥니다.

## 레포 구성

| 폴더 | 내용 |
|---|---|
| `java/` | Java / Spring Boot 라이브러리 (`kr.suhsaechan:sejongpeia`) |
| `python/` | Python 패키지 (`pro-sejongpeia`, import `sejongpeia`) |
| `node/` | Node.js 패키지 (`pro-sejongpeia`, TypeScript) |
| `spec/` | 공통 계약: 포털 흐름, 결과 스키마, 모든 언어 테스트가 쓰는 개인정보 제거 응답 샘플 |

세 언어는 버전 번호 하나를 같이 씁니다 (`version.yml`, 릴리스 워크플로우가 갱신).

## 개발 환경

고치는 언어의 도구만 있으면 됩니다. 동작 변경은 세 언어에 모두 넣습니다.

필요한 것: Git, JDK 17+, Python 3.9+, Node 18+ (문서 사이트 `website/` 는 Node 22.12+).

```bash
git clone https://github.com/Cassiiopeia/pro-sejongpeia.git
cd pro-sejongpeia
```

도구 설치:

```bash
brew install openjdk@17 python node          # macOS
sudo apt install openjdk-17-jdk python3 python3-venv   # Ubuntu / Debian; Node 는 nvm 또는 NodeSource 로 설치
```

```powershell
winget install EclipseAdoptium.Temurin.17.JDK Python.Python.3.12 OpenJS.NodeJS.LTS   # Windows
```

macOS, Linux 에서 테스트:

```bash
./gradlew :sejongpeia:test :sejongpeia:javadoc            # Java
(cd python && python3 -m venv .venv && . .venv/bin/activate && python -m pip install pytest && python -m pytest -q)
(cd node && npm ci && npm test)                           # Node
```

Windows(PowerShell) 에서 테스트:

```powershell
.\gradlew.bat :sejongpeia:test :sejongpeia:javadoc                 # Java
cd python; py -m venv .venv; .\.venv\Scripts\Activate.ps1; python -m pip install pytest; python -m pytest -q; deactivate; cd ..
cd node; npm ci; npm test; cd ..
```

PowerShell 이 activate 스크립트를 막으면 `Set-ExecutionPolicy -Scope Process RemoteSigned` 를 먼저 실행합니다. `scripts/` 의 `.sh` 는 Git Bash 가 필요합니다. Python 스크립트가 인코딩 오류로 실패하면 `$env:PYTHONUTF8 = "1"` 을 설정합니다. Linux 는 CI 가 확인하고, Windows 절차는 실제 장비에서 아직 확인하지 않았습니다.

## 테스트와 점검

수정한 영역의 테스트와 저장소 점검 스크립트를 실행합니다.

```bash
cd python && PYTHONPATH=src python3 -m pytest -q
cd node && npm ci && npm run build && npm test
./gradlew :sejongpeia:test :sejongpeia:javadoc --offline
cd website && npm ci && node --test scripts/*.test.mjs && npm run build && node scripts/check-links.mjs
```

문서 및 계약 점검 스크립트(`PROJECT-SEJONG-DOCS-CHECK`에서도 실행됨):

- `python3 scripts/check-docs.py` — `*.md` 파일의 깨진 상대 링크와 언어 전환 링크 누락 검사
- `python3 scripts/check-api-index.py` — `spec/api-index.json`과 Java·Python·Node 구현 일치 여부 검사
- `python3 scripts/check-fixed-values.py` — README와 사이트 문서 코드 블록 밖의 고정 날짜·프로젝트 버전 금지 검사
- `python3 scripts/test_release_workflows.py` — 릴리스 워크플로우 디스패치 옵션 및 시크릿 미저장 검사

## 실제 포털 연동 테스트

실제 세종대 포털에 로그인하므로 계정을 넣었을 때만 실행됩니다.

- Python·Node: `SEJONG_TEST_STUDENT_ID`, `SEJONG_TEST_PASSWORD` 환경변수를 설정하고 위 명령으로 실행
- Java: `java/src/test/resources/application-dev.yml` 생성 (`.gitignore` 대상)

  ```yaml
  sejong:
    auth:
      test:
        student-id: "본인 학번"
        password: "본인 비밀번호"
  ```

  `SuhSejongAuthEngineTest`의 `실제인증_*` 테스트는 `@Disabled`입니다. 로컬에서만 빼고 실행한 뒤 커밋 전에 되돌립니다.
- 세 언어 한 번에, 결과를 필드별로 비교 (개인정보 출력 없음):

  ```bash
  SEJONG_TEST_STUDENT_ID=... SEJONG_TEST_PASSWORD=... scripts/verify-live.sh
  ```

- 맞는 비밀번호로만 점검 (틀린 비밀번호 시도 없음): `scripts/live-check.sh`. `PROJECT-SEJONG-LIVE-CHECK` 워크플로우가 매일 실행하고, 실패하면 이슈를 엽니다. 로그인을 건너뛴 실행은 `live login not checked` 작업이 실패하고, GitHub 릴리스마다 로그인 점검 여부를 적습니다.

> 비밀번호를 여러 번 틀리면 포털 계정이 잠길 수 있습니다. 실패하면 반복 실행하지 말고 원인을 먼저 확인하세요.

## 포털이 바뀌었을 때

1. `spec/PORTAL_FLOW.md`와 `spec/contract.json` 수정 (응답 모양이 바뀌었으면 `spec/fixtures/`도, 개인정보는 제거). 언어별 contract 테스트는 상수가 `spec/contract.json`과 같아질 때까지 실패합니다
2. Java, Python, Node를 **한 PR에서** 같이 수정
3. 언어별 테스트와 `scripts/verify-live.sh` 실행

## 문서 언어

- 커뮤니티 문서(`README`, `CONTRIBUTING`, `CODE_OF_CONDUCT`, `SECURITY`, `SUPPORT`)와 `docs/` 문서는 `X.md` 가 영어, `X.ko.md` 가 한국어입니다. 새 언어는 `X.<언어코드>.md` 로 추가합니다.
- 문서 맨 위 언어 전환 줄에 같은 문서의 모든 언어를 링크합니다 (예: `[English](CONTRIBUTING.md) | 한국어`).
- 문서를 고치면 번역도 같은 PR에서 고칩니다. 번역을 못 하면 PR 설명에 적어 주세요.
- `README.md`의 `## Latest version :` 줄은 릴리스 워크플로우가 갱신하므로 직접 고치지 않습니다.
- 확인: `python3 scripts/check-docs.py` (깨진 상대 링크, 언어 전환 링크 누락). PR에서도 `PROJECT-SEJONG-DOCS-CHECK`가 실행됩니다. 사용자용 문서(README, 사이트)에는 확인 날짜나 프로젝트 버전 같은 고정값을 적지 않으며 `python3 scripts/check-fixed-values.py`가 코드 블록 밖의 날짜·버전을 막습니다.

## 새 정보 출처 추가하기

학교가 주는 새 정보(개설강좌, 식단 같은 공개 데이터)를 추가하는 방법입니다. 소스는 서로 독립적이고, 공통 계층(`common`: 에러, HTTP 전송, 버전)만 함께 씁니다. 인증(`auth`)도 공개 데이터와 같은 하나의 소스입니다. 그래서 내 소스만 만들면 다른 소스를 건드릴 필요가 없습니다.

1. **이슈로 제안**합니다 (**Data source proposal** 양식을 쓰세요). 출처 위치, 로그인 필요 여부, 요청 형태(JSON 또는 HTML), 필드, 개인정보 포함 여부를 적어 주세요. JSON이 아니고 HTML만 있는 정보는 기본 원본으로 삼지 않습니다.
2. **계약을 먼저** 씁니다: 주소, 요청 키, 고정 값은 `spec/contract.json`의 `publicData`에 넣고 (언어별 상수는 각자 두며 계약 테스트가 일치를 검사합니다), `spec/PUBLIC_DATA.md`에 메서드, 요청, 필드 대응을 한 줄씩 추가합니다. 확인한 날짜와 확인한 계정 종류도 적습니다. 에이전트용 메서드 목록 `spec/api-index.json`에도 같은 메서드를 추가합니다 (인자, 반환 모델, Java 시그니처). 세 언어 구현과 어긋나면 `python3 scripts/check-api-index.py`가 실패합니다.
3. **합성 fixture와 기대 결과**를 만듭니다: `scripts/generate-public-data-fixtures.py`의 `FIXTURES`와 출처별 `map_*()` 함수에 추가하고(`map_all()`이 합칩니다) 실행합니다. 실제 응답을 복사하지 않고, 교직원 이름 같은 개인 식별 값은 넣지 않습니다.
4. **Java, Python, Node를 한 PR에서** 구현합니다. 출처마다 파일 하나(`<출처>_source.py`, `<출처>Source.ts`, `<출처>Source.java`)에 요청 조립과 변환을 두고 `SejongPublicData`에는 공개 메서드 한 줄만 더합니다. 캐시와 실패 격리는 공유 파일(`fetcher`)을 그대로 씁니다. 값 규칙(없으면 빈 문자열, `extra`)은 계약을 따릅니다.
5. **테스트는 필요한 만큼만**: fixture 결과가 기대 결과와 같은지 하나면 충분합니다. 학교 서버를 부르는 테스트는 넣지 않습니다.
6. **형태 점검**에 항목을 추가합니다 (`scripts/probe-public-data.py`의 `SOURCES` 표에 한 줄, 계정 없이 도는 점검).
7. 아래 `새 기능을 추가했다면` 노출 체크를 확인합니다.

의존 규칙은 테스트가 지킵니다. 세 계층으로 나뉩니다: 공통(`common`)은 어떤 소스도 임포트하지 않고, 소스(`auth`, `public_data`)는 공통만 임포트하며 서로 임포트하지 않습니다(`python/tests/test_dependency_rules.py`, `node/test/dependencyRules.test.mjs`, Java `DependencyRulesTest`). 공개 데이터 안에서도 출처 파일(`*_source`)끼리와 진입점(`client`)은 서로 임포트하지 않고 공유 파일(`fetcher`, `row_reader`, `models`)만 씁니다. 규칙에 걸리면 공유가 필요한 부분을 `common`으로 옮기세요. 최상위 진입점(`__init__.py`, `index.ts`, Spring `config`)은 조립만 하므로 모든 계층을 가져올 수 있습니다.

**폴더 구조** (세 언어 같은 모양)

| 계층 | Python `python/src/sejongpeia/` | Node `node/src/` | Java `java/src/main/java/kr/suhsaechan/sejongpeia/` |
|---|---|---|---|
| 공통 | `common/` (`errors`, `transport`, `version`) | `common/` (`errors`, `transport`, `version`) | `common/` (`exception`, `util`, `http`, `config`) |
| 인증 | `auth/` (`client`, `parsers`, `portal_main_parser`, `models`) | `auth/` (`client`, `parsers`, `portalMainParser`, `models`) | `auth/` (`client`, `parser`, `model`, `service`) |
| 공개 데이터 | `public_data/` (`client`, `fetcher`, `row_reader`, `models`, `*_source`) | `publicData/` (`client`, `fetcher`, `rowReader`, `queries`, `models`, `*Source`) | `publicdata/` (`SejongPublicData`, `*Source`, `PublicDataFetcher`, `model`) |
| 조립 | `__init__.py` | `index.ts` | `config/` (Spring 자동 설정, TLS 초기화) |

**코드를 놓을 위치** (공개 데이터 소스 기준, 메서드 하나에 파일 세 곳이 대응합니다)

| 언어 | 메서드와 요청 | 결과 모델 | 테스트 |
|---|---|---|---|
| Python | `python/src/sejongpeia/public_data/<출처>_source.py` (요청, 변환), 공개 메서드 한 줄은 `client.py` | `public_data/models.py` | `python/tests/test_public_data.py` |
| Node | `node/src/publicData/<출처>Source.ts` (요청, 변환), 공개 메서드 한 줄은 `client.ts`, 인자 객체는 `queries.ts` | `publicData/models.ts` | `node/test/publicData.test.mjs` |
| Java | `publicdata/<출처>Source.java` (요청, 변환), 공개 메서드는 `SejongPublicData.java` | `publicdata/model/` | `SejongPublicDataTest.java` |

- 메서드 이름은 Python `snake_case`, Node와 Java `camelCase`입니다. 쓰지 않은 학교 필드는 `extra`에 담습니다.
- 로그인이 필요한 소스는 이 절차의 대상이 아닙니다. 소스끼리는 서로 임포트할 수 없어서 로그인 세션을 어떻게 나눌지 설계가 필요하니, 이슈에서 먼저 방향을 맞춰 주세요.
- 공개 메서드나 결과 필드를 더하거나 바꾸면 [API 안정성 정책](docs/API_STABILITY.ko.md)의 「공개 API」 목록과 [통합 예시](docs/INTEGRATION_EXAMPLES.ko.md)가 여전히 맞는지 확인하세요.

## 새 기능을 추가했다면

기능은 만들었다고 끝이 아닙니다. 사용하는 사람이 보는 모든 곳에 드러나야 합니다. PR을 올리기 전에 확인하세요 (PR 템플릿에도 같은 체크리스트가 있습니다).

- README 한국어·영어: 기능 소개와 사용 예시, 필드가 늘었다면 `결과 필드` 표
- `python/README.md`, `node/README.md`: PyPI, npm 패키지 페이지
- `spec/`: 계약 문서, `spec/contract.json`, 합성 fixture
- 소개 사이트(`website/`, 한국어·영어 문서): 기능 소개, 레퍼런스, 가이드. `main`에 머지되면 자동으로 배포되므로 같은 PR에서 함께 고칩니다
- 패키지 설명과 키워드: `python/pyproject.toml`, `node/package.json`, `java/build.gradle`
- 릴리즈 노트에 들어갈 한 줄 요약 (커밋 메시지)
- 홍보 문구는 실제로 지원하는 기능만 씁니다

## AI·에이전트 기여 정책

- 코딩 에이전트가 쓴 PR도 환영합니다. PR을 올리는 사람이 [AGENTS.md](AGENTS.md)의 명령을 직접 실행해 통과를 확인하고, PR 설명에 사용한 에이전트(예: Claude Code, Codex)를 적어 주세요.
- 개인정보와 학교의 실제 응답을 코드, fixture, 이슈, PR에 넣지 않습니다. 합성 값만 씁니다.
- 검토 기준은 사람이 쓴 PR과 같습니다. 올린 사람이 변경 내용을 설명할 수 있어야 합니다.

## PR

- 브랜치는 `main` 기준으로 만듭니다.
- 동작이 바뀌면 테스트를 함께 추가합니다. 파서 변경은 `spec/fixtures/`에 샘플을 두고 모든 언어가 같은 기대값을 쓰게 합니다.
- 로그·예외 메시지에 비밀번호나 개인정보가 남지 않는지 확인합니다.
- 코드 주석은 한 줄 요약만 둡니다. 인자, 반환, 실패 동작 같은 상세 설명은 `spec/api-index.json`에 적습니다 (사이트 `api.json`과 문서가 여기서 생성됩니다).

## 라이선스

기여한 코드는 [MIT 라이선스](LICENSE)로 배포됩니다.
