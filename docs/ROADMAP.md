# ROADMAP — 검증 가능한 단계로 현대화를 마무리하고 유지하는 계획

이 문서는 **설계**다. 여기 적힌 일은 아직 하나도 실행하지 않았다(코드·테스트·데이터를 바꾸지 않는다). 실행 기록은 단계마다 `docs/reviews/STAGE_REVIEWS.md` 한 파일에 계속 이어 쓴다.

## 0. 출발 상태와 이 계획이 필요한 이유

- `main`은 이미 Wagtail 8.1 · Django 6.1 · Python 3.12 · Bootstrap 5이고 테스트 38개가 통과한다(`UPGRADE.md`). 다만 그 작업은 **하네스 없이** 한 번에 했다. 영향 분석·ID·매핑 없이 끝냈기 때문에 "무엇이 검증되었고 무엇이 비어 있는가"를 지금 문서와 도구로 비로소 말할 수 있다.
- 남은 일(근거: `docs/FEATURE_CHECKLIST.md`, `UPGRADE.md`):
  1. 테스트 38개가 서로 다른 방식으로 쓰여 있다(표준은 `TEST_STANDARDS.md`).
  2. 기능 50개 중 **11개는 테스트가 하나도 없다**(`harness.py matrix`). ❓ 항목과 의심 동작 S-01~S-22는 결정·고정이 안 됐다.
  3. 작업 DB `bakerydemodb`는 **아직 2.16 시점 그대로**다(판을 건너뛰어 `migrate`하면 검색 기록이 사라진다).
  4. 운영 설정에 알려진 위험이 있다(S-10 · S-12 · S-13 · S-14 · S-19).
  5. 브라우저가 필요한 동작(드롭다운 · 햄버거 · 이동 경로)은 사람 점검에 의존한다.
- 그래서 다섯 단계로 나눈다. 앞 단계가 뒤 단계의 안전망이 되는 순서다.

| 단계 | 이름 | 한 줄 목적 |
|---|---|---|
| S1 | 테스트 기반 정비 | 기대값은 그대로 두고 테스트 38개를 표준 형태로 옮긴다 |
| S2 | 빈 기능 채우기와 현재 동작 고정 | 모든 기능에 테스트가 있게 하고 의심 동작을 사람이 결정한다 |
| S3 | 작업 DB 단계별 이주 리허설 | `bakerydemodb`를 판마다 한 번씩 사본에서 올려 본다 |
| S4 | 운영·보안 설정 정리 | 운영 경로의 알려진 위험을 결정에 따라 처리하고 컨테이너에서 확인한다 |
| S5 | 프런트 검증과 최종 릴리스 | 브라우저 점검 · 전체 회귀 · 최종 병합 |

## 1. 모든 단계에 공통인 규칙

### 1.1 단계의 시작·끝 절차 (순서 고정)

| # | 시점 | 하는 일 | 명령 |
|---|---|---|---|
| 1 | 시작 | 기준 상태가 녹색인지 확인 | `python3 tools/harness.py gate` |
| 2 | 시작 | 시작 표시를 남긴다(로컬 태그) | `git tag roadmap/sN-start` |
| 3 | 작업 전 | 바꿀 파일이 정해질 때마다 영향 범위를 본다 | `python3 tools/harness.py impact` |
| 4 | 작업 중 | 영향받는 테스트만 돌린다(확정 못 하면 도구가 전체를 고른다) | `python3 tools/harness.py run` |
| 5 | 작업 후 | 시작 태그와 비교해 단계 전체의 영향을 본다 | `python3 tools/harness.py impact --base roadmap/sN-start` |
| 6 | 작업 후 | 그 범위만 실행한다 | `python3 tools/harness.py run --base roadmap/sN-start` |
| 7 | 끝 | 전체 회귀와 시스템 점검 | `python3 tools/harness.py gate` |
| 8 | 끝 | 기록 3종(§4)을 `STAGE_REVIEWS.md`에 추가하고 사람이 검토 | — |

- 3~6은 "작업 전후에 git diff 영향 분석 → 매핑된 테스트만 실행"이다. 매핑에 없는 파일, 설정, URL, 마이그레이션, 픽스처, requirements는 도구가 **전체 회귀**로 올린다(`docs/traceability/README.md` §3).
- 7의 전체 회귀는 단계를 닫을 때 **항상** 한다. 선별 실행은 작업 중의 속도용이지 통과 증거가 아니다.
- 커밋은 의미 단위(의존성 · 코드 · 테스트 · 문서 분리), 제목은 영문으로 수행한 작업만(`CLAUDE.md`). 푸시는 사용자가 요청할 때만.

### 1.2 다음 단계로 넘어가는 조건

다음 **모두**가 기록으로 남아야 다음 단계를 시작한다. 하나라도 비면 멈추고 사람에게 보고한다.

1. 그 단계의 **완료 기준**(§3)을 모두 충족했다.
2. `harness.py gate`가 PASS이고 결과가 검증 기록에 있다.
3. 검토 기록의 판정이 `승인`이다(사람이 서명). `조건부`면 조건을 해소한 뒤 다시 검토한다.
4. 열린 결정 사항(`결정 대기`)이 다음 단계에 영향을 주지 않거나, 다음 단계가 그 결정에 의존하지 않는다고 적혀 있다.

### 1.3 금지·승인 사항 (전 단계)

- 테스트를 고쳐서 통과시키지 않는다. 기대값 변경은 무엇이 왜 바뀌는지 보고하고 **승인받은 뒤**, 결정 ID와 함께 기록한다.
- `bakerydemodb`와 `bakerydemo/media/`는 S3에서 사용자가 명시적으로 허락하기 전에는 건드리지 않는다. 서버를 띄울 때도 사본을 쓴다.
- 의심 동작(§6 S-nn)은 **사람이 결정하기 전에는 고치지 않는다**. 결정은 `고정`(현재 동작을 테스트로 못 박음) 또는 `수정`(기대값 변경 승인 후 수정) 중 하나.
- 새 의존성은 추가하지 않는다. 필요해 보이면 멈추고 묻는다.
- 새 ID를 만들 때는 먼저 `FEATURE_CHECKLIST.md`에 예약하고, 용어 사전을 바꿔야 하면 별도 커밋으로 승인받는다.

## 2. 단계 개요 (한눈에)

| | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| 바꾸는 것 | `bakerydemo/tests/*` | `bakerydemo/tests/*`, 결정 시 해당 앱 코드 | 사본 DB, (필요 시) 마이그레이션·픽스처 | `settings/production.py`·`base.py`, Docker 파일 | `static/`, 템플릿, 문서 |
| 앱 동작 변화 | 없음 | 결정으로 `수정`한 것만 | 없음(데이터만) | 결정으로 `수정`한 것만 | 없음 |
| 선별 실행의 모양 | 테스트 파일 자체 → 그 파일의 테스트 | 변경된 코드의 기능 + 새 테스트 | 마이그레이션 = 전역 → 항상 전체 | 설정 = 전역 → 전체, 운영 파일 = OPS | 템플릿·CSS = 여러 기능 |
| 사람 결정 | 단언 diff 검토 | §6 결정, 고정/수정 | 원본 DB 교체 허락 | 설정 값·정책 | 시각 확인, 병합 승인 |

## 3. 단계별 계획

### S1 — 테스트 기반 정비

| 항목 | 내용 |
|---|---|
| 목적 | 기존 테스트 38개를 **단언은 그대로** 두고 표준 형태(Given–When–Then, Factory, 도우미, 케이스 표)로 옮겨, 이후 단계에서 테스트를 더하기 쉬운 바닥을 만든다. |
| 선행 조건 | 베이스라인 기록(`STAGE_REVIEWS.md` B-0)의 `gate`가 PASS. 이 문서와 `TEST_STANDARDS.md`를 사람이 승인. |
| 대상 | 현재 테스트가 있는 기능 전부(`harness.py matrix`에서 테스트 수 ≥ 1)와 기존 테스트 38개. |
| 범위 | **포함**: `bakerydemo/tests/*.py`, 새 `tests/factories.py`·`tests/assertions.py`, `registry.json`의 `locator`. **제외**: 앱 코드, 설정, 템플릿, 픽스처, 테스트의 단언 값, 새 기능 테스트, 새 의존성. |
| 방법 | ① 작업 전 `manage.py test bakerydemo.tests -v 2`의 결과를 저장(테스트별 통과 여부). ② 테스트 파일 하나씩: 주석으로 G–W–T를 나누고, 반복되는 데이터 준비는 Factory로, 반복 단언은 도우미로 옮긴다. 같은 흐름에서 입력만 다른 것(빵·검색 페이지 경계, 알려진 URL, 위치 전체 렌더)은 케이스 표 + `subTest`로. ③ 파일마다 `harness.py run`, 단계 끝에 전체. ④ 작업 후 같은 방식으로 결과를 저장해 **테스트 ID별 통과 여부를 전후 비교**. ⑤ 단언 줄의 diff를 사람이 확인(값이 바뀐 줄 0). |
| 예상 결과 | 38개 테스트가 같은 결과(전부 통과), ID 38개 그대로, 중복 준비 코드 감소, 도우미 재사용 근거가 보임. |
| 완료 기준 | (1) 전후 결과 비교표에서 **통과 여부 차이 0**. (2) `harness.py validate` 오류 0, 삭제·변경된 ID 0. (3) 모든 기능 테스트에 G–W–T 3구간 주석, 외부에서 보이는 결과만 단언. (4) 단언 값이 바뀐 diff 줄 0(사람 확인). (5) `-W error::DeprecationWarning` 통과. (6) 새 의존성 0. |
| 기능 ID | 39개 — F-ADMIN-001 · F-ADMIN-002 · F-ADMIN-005 · F-ADMIN-007 · F-ADMIN-008 · F-API-001 · F-API-002 · F-BLOG-001 · F-BLOG-002 · F-BLOG-003 · F-BLOG-004 · F-BREAD-001 · F-BREAD-002 · F-BREAD-003 · F-FORM-001 · F-FORM-002 · F-FORM-003 · F-GALLERY-001 · F-HOME-001 · F-HOME-003 · F-LOCATION-001 · F-LOCATION-002 · F-LOCATION-003 · F-NAV-001 · F-NAV-002 · F-NAV-003 · F-NAV-004 · F-NAV-005 · F-NAV-006 · F-NAV-007 · F-NAV-008 · F-OPS-001 · F-PAGE-001 · F-PAGE-002 · F-PAGE-003 · F-SEARCH-001 · F-SEARCH-002 · F-SEARCH-003 · F-SEARCH-004 |
| 코드 | `bakerydemo/tests/test_public_site.py`, `bakerydemo/tests/test_api_and_admin.py`, 새 `bakerydemo/tests/factories.py`·`assertions.py`, `bakerydemo/tests/base_case.py`(전역 파일 — 바꾸면 전체 회귀) |
| 테스트 ID | 기존 38개 전부 — T-ADMIN-001-FUNC-001 · T-ADMIN-002-FUNC-001 · T-ADMIN-002-FUNC-002 · T-ADMIN-005-FUNC-001 · T-ADMIN-005-FUNC-002 · T-ADMIN-007-FUNC-003 · T-API-001-FUNC-001 · T-API-001-FUNC-002 · T-API-001-FUNC-010 · T-API-002-FUNC-001 · T-BLOG-001-FUNC-001 · T-BLOG-003-FUNC-001 · T-BLOG-003-FUNC-004 · T-BLOG-004-FUNC-001 · T-BREAD-001-FUNC-001 · T-BREAD-002-FUNC-008 · T-BREAD-003-FUNC-001 · T-FORM-001-FUNC-001 · T-FORM-002-FUNC-001 · T-FORM-003-FUNC-001 · T-GALLERY-001-FUNC-001 · T-HOME-001-FUNC-001 · T-LOCATION-001-FUNC-004 · T-LOCATION-002-FUNC-001 · T-NAV-001-FUNC-001 · T-NAV-001-FUNC-008 · T-NAV-002-FUNC-001 · T-NAV-003-FUNC-001 · T-NAV-005-FUNC-001 · T-NAV-007-FUNC-001 · T-NAV-008-FUNC-001 · T-OPS-001-FUNC-001 · T-PAGE-001-FUNC-004 · T-SEARCH-001-FUNC-001 · T-SEARCH-001-FUNC-010 · T-SEARCH-002-FUNC-007 · T-SEARCH-003-FUNC-001 · T-SEARCH-004-FUNC-001 (목록의 원본은 `registry.json`) |
| 하네스 명령 | 매 파일: `python3 tools/harness.py run`  ·  단계 끝: `python3 tools/harness.py impact --base roadmap/s1-start` → `run --base roadmap/s1-start` → `gate` |
| 위험·대응 | 도우미를 만들다 단언이 약해짐 → 단언 diff 사람 확인 · `base_case.py`를 바꾸면 전체 회귀가 되므로 별도 커밋 · Factory가 픽스처 데이터와 충돌 → 테스트 안에서 만든 객체만 롤백되는지 확인 |

### S2 — 빈 기능 채우기와 현재 동작 고정

| 항목 | 내용 |
|---|---|
| 목적 | 활성 기능 50개 모두에 테스트가 있게 하고, ❓로 남은 경계와 의심 동작(S-01~S-22)을 사람의 결정에 따라 **고정 또는 수정**한다. |
| 선행 조건 | S1 종료 승인. 결정 목록(§6 S-nn별 `고정`/`수정`)을 사람이 만들었다 — 결정 전 항목은 `결정 대기`로 두고 그 항목의 테스트는 쓰지 않는다. |
| 대상 | 테스트 없는 11개: HOME-002 · HOME-004 · NAV-009 · LOCATION-004 · API-003 · ADMIN-003 · ADMIN-004 · ADMIN-006 · OPS-002 · OPS-003 · OPS-004. 그 밖의 ❓: BREAD-002 경계 · SEARCH-002 경계 · GALLERY-001 이미지 1장 · LOCATION-004 시각 · ADMIN-001 로그인·로그아웃 · NAV-006 메시지 소멸. |
| 범위 | **포함**: 위 기능의 새 테스트(`tests/`), 시각 고정 도우미·Factory 확장, 결정이 `수정`인 항목의 앱 코드(항목마다 별도 커밋). **제외**: OPS-003의 실서비스 연결(S4), 브라우저 동작(S5), 결정 전 항목. |
| 방법 | ① `FEATURE_CHECKLIST.md`에 예약된 ID 순서대로, 기능 하나씩 G–W–T 테스트를 쓴다(예: `T-HOME-004-FUNC-001`…). ② 데이터는 `SiteTestCase` + Factory(L1~L4). ③ **현재 동작을 먼저 실행해 확인**한 뒤(`FEATURE_CHECKLIST.md` §7의 "아직 실행하지 않음" 목록) 단언을 쓴다 — 확인 전에는 ❓로 둔다. ④ `수정` 결정 항목은 (a) 현재 동작을 고정하는 테스트 → (b) 승인된 기대값으로 바꾸는 별도 커밋 순서로, 바뀐 기대값마다 결정 ID를 기록한다. ⑤ 매 기능마다 `harness.py run`. ⑥ 브라우저·외부 서비스가 필요한 기능(NAV-009, OPS-002, OPS-003)은 서버 쪽에서 확인 가능한 부분(마크업 속성, 설정 값, 정적 파일 존재)만 여기서 테스트로 만들고 나머지는 S4·S5 항목에 넘긴다. |
| 예상 결과 | `harness.py validate --strict`에서 "테스트 없는 활성 기능" 0. 새 테스트가 현재 코드에서 전부 통과. 의심 동작마다 결정(고정/수정)과 근거가 기록됨. |
| 완료 기준 | (1) `validate --strict` 오류 0. (2) 새 테스트 전부 통과 + 기존 38개 결과 불변(S1 비교표와 동일). (3) 예약 ID 중 만든 것과 안 만든 것이 `FEATURE_CHECKLIST.md`에 구분되어 기록(안 만든 이유 명시). (4) 모든 `수정` 결정은 승인 기록과 별도 커밋이 있다. (5) `gate` PASS. |
| 기능 ID | F-HOME-002 · F-HOME-004 · F-NAV-009 · F-NAV-006 · F-LOCATION-004 · F-API-003 · F-ADMIN-001 · F-ADMIN-003 · F-ADMIN-004 · F-ADMIN-006 · F-BREAD-002 · F-SEARCH-002 · F-GALLERY-001 · F-OPS-002 · F-OPS-003 · F-OPS-004 |
| 코드 | `bakerydemo/tests/*`, `bakerydemo/base/models.py::HomePage`, `bakerydemo/locations/models.py::{LocationPage, LocationOperatingHours, OperatingHours}`, `bakerydemo/api.py`, `bakerydemo/base/wagtail_hooks.py`, 결정이 `수정`인 경우 해당 `models.py`·템플릿 |
| 테스트 ID(예약, 만들 대상) | `T-HOME-002-FUNC-001~003 · SEC-001` · `T-HOME-004-FUNC-001~006` · `T-LOCATION-004-FUNC-001~006 · REG-001/002` · `T-API-003-FUNC-001~004 · SEC-001` · `T-ADMIN-003-SEC-001~006` · `T-ADMIN-004-FUNC-001~003 · INT-001~005` · `T-ADMIN-006-FUNC-001 · INT-001~004` · `T-ADMIN-001-FUNC-002~005 · SEC-001~004` · `T-BREAD-002-FUNC-001~007` · `T-SEARCH-002-FUNC-001~006` · `T-GALLERY-001-FUNC-002~006` · `T-NAV-006-INT-001/002` · `T-NAV-009-INT-001~003`(서버 쪽 부분) |
| 하네스 명령 | `python3 tools/harness.py show F-HOME-004` (기능의 코드·테스트 확인) · `harness.py impact` / `run` (기능마다) · 끝: `validate --strict` → `impact --base roadmap/s2-start` → `run --base roadmap/s2-start` → `gate` |
| 위험·대응 | 의심 동작을 모르고 정상으로 고정 → 고정 테스트 이름·주석에 S-nn 표시 · 시각 의존 테스트가 불안정 → 시각 고정 도우미만 사용 · 예약 ID가 현실과 맞지 않으면 체크리스트를 먼저 고친다 |

### S3 — 작업 DB 단계별 이주 리허설

| 항목 | 내용 |
|---|---|
| 목적 | 아직 2.16 상태인 `bakerydemodb`를 `UPGRADE.md`와 같은 판 경로로 **판마다 한 번씩** 사본에서 올려, 데이터(페이지·사용자·검색 기록·문의 제출)가 보존됨을 증명한다. 원본은 사람이 허락할 때만 교체한다. |
| 선행 조건 | S2 종료 승인. **사용자가 `bakerydemodb` 사본 작성과 최종 교체 여부를 명시적으로 허락**(CLAUDE.md의 "건드리지 않는다" 해제 범위 기록). 판 경로를 공식 문서(Upgrading Wagtail 표, Django 릴리스 노트)로 그 시점에 다시 확인. |
| 대상 | 작업 DB 사본 1개, 판 경로(`UPGRADE.md` 기준: 2.16 → 3.0 → 4.0 → 4.1 → 4.2 → 5.0 → 5.1 → 5.2 → 6.0 → … → 7.x → 8.1; 실행 시 문서로 확정). |
| 범위 | **포함**: 사본 DB, 단계별 가상환경(스크래치패드 안), 필요하면 마이그레이션·픽스처의 최소 수정. **제외**: 원본 `bakerydemodb`(허락 전), `media/`, 앱 기능 변경. |
| 방법 | ① 원본을 읽기 전용으로 복사(체크섬 기록). ② 시작 상태의 개수·핵심 값을 `기준 질의`로 기록(페이지 31 · 사용자 1 · 마이그레이션 185 · 문의 제출 1 · 검색어 N · 조회수 합). ③ 판마다: 그 판을 설치 → `migrate` → 기준 질의 재실행 → 값 비교 → 필요 시 해당 판의 `check`. **판을 건너뛰지 않는다**(6.0의 `Query` 복사 마이그레이션이 no-op이라 5.2를 거치지 않으면 검색 기록이 사라진다). ④ 끝에서 목표 판으로 서버를 띄워(사본으로, 127.0.0.1) 공개 페이지·관리자 로그인·검색을 확인. ⑤ 값이 달라진 곳은 원인을 적고 사람 결정. |
| 예상 결과 | 각 판 이주 후 기준 질의 값이 시작과 같거나(차이는 설명됨), 새 판의 필수 필드(예: `Page.locale`, JSON 필드 변환)가 채워져 있다. |
| 완료 기준 | (1) 판마다 이주 기록(통과/실패·기준 질의 비교표)이 있다. (2) 최종 사본에서 페이지 31 · 사용자 1 · 문의 제출 1 · 검색어(원본 N건) 보존. (3) `manage.py check` · `makemigrations --check --dry-run` 이상 없음. (4) 전체 회귀 PASS(마이그레이션이 바뀌었다면 전체 회귀가 자동 선택됨). (5) 원본 교체는 사람이 승인했을 때만, 승인 전엔 원본 불변(체크섬 동일). |
| 기능 ID | F-OPS-001 · F-OPS-004 · F-ADMIN-001 · F-ADMIN-002 · F-SEARCH-004 · F-FORM-002 · F-PAGE-003 |
| 코드 | `bakerydemo/*/migrations/*.py`, `bakerydemo/base/fixtures/bakerydemo.json`, `requirements/*`, `bakerydemo/settings/base.py` (모두 `global` → 변경 시 전체 회귀) |
| 테스트 ID | `T-OPS-001-FUNC-001`(기존) · `T-SEARCH-004-FUNC-001`(기존) · `T-FORM-002-FUNC-001`(기존) · `T-ADMIN-001-FUNC-001`(기존) · 새로 만들 `T-OPS-004-INT-001/002 · REG-001~003`(이주 후 데이터 보존을 사본 DB에서 검사하는 테스트 — 테스트 DB가 아닌 사본 DB를 읽기만 함) |
| 하네스 명령 | 판마다: `python3 tools/harness.py impact` (마이그레이션/요구사항이 바뀌면 전체로 판정되는지 확인) → `python3 tools/harness.py run` → 끝: `python3 tools/harness.py gate` |
| 위험·대응 | 판 건너뜀 → 경로 표를 실행 기록에 두고 한 칸씩 체크 · 원본 훼손 → 읽기 전용 사본과 체크섬, 서버는 사본만 · 데이터 마이그레이션이 되돌릴 수 없음 → 판 직전 사본을 보관하고 실패 시 그 지점부터 재개 |

### S4 — 운영·보안 설정 정리

| 항목 | 내용 |
|---|---|
| 목적 | 알려진 운영 위험(S-10 지도 키 · S-12 Site 호스트 · S-13 메일/기본 URL · S-14 `ALLOWED_HOSTS=*` · S-19 예제 관리자 비밀번호)을 **사람이 정한 방식으로** 처리하고, 컨테이너 경로를 다시 확인한다. |
| 선행 조건 | S3 종료 승인. 항목별 결정(`고정`/`수정`)과 값의 출처(환경변수 이름 등)를 사람이 정함. |
| 대상 | `settings/production.py`, `settings/base.py`의 키·호스트, Docker 관련 파일, 운영용 requirements. |
| 범위 | **포함**: 위 항목 중 `수정`으로 결정한 것, OPS-003의 서버 쪽 테스트(설정 로딩), 컨테이너 빌드·기동 확인. **제외**: 실제 S3·GCS·Elasticsearch·SMTP 서비스(테스트는 대체물로 연결 설정만), Heroku·Vagrant·Travis(`UPGRADE.md`에 미확인으로 남김). |
| 방법 | ① 결정별로 `고정` = 현재 값을 `REG`/`SEC` 테스트로 기록(`T-OPS-003-SEC-001/002`), `수정` = 승인된 새 값으로 바꾸고 테스트 기대값을 같은 커밋에서 갱신(결정 ID 기록). ② 환경변수 조합(PostgreSQL · Redis · S3 · GCS · ES)마다 설정 모듈을 로드해 `STORAGES`·`WAGTAILSEARCH_BACKENDS`·`DATABASES`가 기대대로인지 검사(`T-OPS-003-FUNC-001~006`, `INT-001/002`). ③ 이미지를 빌드하고 compose(PostgreSQL 17 · Redis)로 띄워 URL 9종(`/`, `/breads/`, `/blog/`, `/search/?q=bread`, `/api/v2/pages/`, `/admin/login/`, `/sitemap.xml`, `/static/css/main.css`, `/media/…`)이 200인지 확인 — 사본 DB, 127.0.0.1만, 끝나면 내가 띄운 컨테이너·이미지·볼륨 정리. |
| 예상 결과 | 위험 항목마다 "고정됨" 또는 "수정됨"과 근거가 있고, 이미지가 빌드·기동되며 URL 9종이 200. |
| 완료 기준 | (1) S-10·12·13·14·19 각각에 결정과 테스트가 있다. (2) OPS-003 예약 케이스 중 서버 쪽에서 가능한 것이 모두 통과하고, 불가능한 것은 이유가 기록됨. (3) 컨테이너 URL 9종 200 기록. (4) `gate` PASS(설정은 `global`이라 전체 회귀가 자동 선택됨). (5) 비밀 값이 저장소에 새로 들어가지 않음(diff 검색 기록). |
| 기능 ID | F-OPS-002 · F-OPS-003 · F-LOCATION-002 · F-API-001 · F-NAV-008 · F-FORM-002 · F-ADMIN-001 |
| 코드 | `bakerydemo/settings/production.py`, `bakerydemo/settings/base.py`, `bakerydemo/wsgi.py`, `Dockerfile`, `docker-compose.yml`, `docker-entrypoint.sh`, `requirements/production.txt`, `bakerydemo/settings/local.py*.example`, `Procfile`, `app.json` |
| 테스트 ID | `T-OPS-003-FUNC-001~006 · INT-001/002 · SEC-001/002`(새) · `T-OPS-002-FUNC-001~003 · REG-001`(새) · `T-LOCATION-002-FUNC-001`(기존) · `T-API-001-FUNC-001`(기존) · `T-NAV-008-FUNC-001`(기존) · `T-FORM-002-FUNC-001`(기존) |
| 하네스 명령 | `python3 tools/harness.py show F-OPS-003` · `impact`(설정 변경 → 전체 회귀 판정 확인) · `run` · `gate` + 컨테이너 확인은 `docs/reviews/STAGE_REVIEWS.md`에 명령과 결과를 붙인다 |
| 위험·대응 | 비밀 값이 기록·커밋에 섞임 → 값은 환경변수 이름만 문서화, 실제 값은 기록하지 않음 · 컨테이너 잔여물 → 이름 접두사로 내가 만든 것만 정리 · 설정 변경이 전 기능에 퍼짐 → 도구가 전체 회귀로 판정 |

### S5 — 프런트 검증과 최종 릴리스

| 항목 | 내용 |
|---|---|
| 목적 | 브라우저에서만 보이는 동작(햄버거 · 드롭다운 · 이동 경로 · 페이지네이션 숨김)을 원본과 나란히 확인하고, 전체 회귀로 최종 병합 가능한 상태임을 증명한다. |
| 선행 조건 | S4 종료 승인. 원본 환경 `.venv`(Python 3.10 · Wagtail 2.16)가 남아 있어 사본 DB로 기준선을 다시 볼 수 있다. |
| 대상 | 공개 페이지 전체의 레이아웃과 상호작용, 문서 마무리. |
| 범위 | **포함**: 헤드리스 Chrome 점검, `static/css/main.css`·템플릿의 필요한 보정, `UPGRADE.md`·체크리스트·로드맵 갱신, 오래된 주석·미사용 템플릿 정리(사람 승인). **제외**: 새 기능, 8.x opt-in 기능(별도 결정). |
| 방법 | ① 원본(2.16, 사본 DB)과 현행을 같은 폭(500/600/767/768/1200)으로 띄워 점검 항목표(§3.1)를 채운다. ② 차이는 `허용`(문서화) 또는 `수정` 중 사람이 결정, 수정은 템플릿/CSS를 바꾼 뒤 `impact`가 고른 테스트 + 점검 재실행. ③ `harness.py gate`로 전체 회귀·`check`·`makemigrations --check`. ④ 문서 갱신 후 최종 병합 준비. |
| 예상 결과 | 점검표의 모든 행에 `동일`/`허용(근거)`/`수정됨` 중 하나가 있고, 게이트가 PASS. |
| 완료 기준 | (1) 점검표 빈 칸 0. (2) `gate` PASS(전체 회귀, DeprecationWarning을 오류로). (3) `harness.py validate --strict` 오류 0. (4) 모든 단계 검토 기록 `승인`. (5) `UPGRADE.md`가 실제 상태와 일치. (6) 사람이 최종 병합을 승인. 푸시는 사용자가 요청할 때만. |
| 기능 ID | F-NAV-001 · F-NAV-002 · F-NAV-003 · F-NAV-004 · F-NAV-009 · F-HOME-001 · F-BREAD-001/002/003 · F-BLOG-001~004 · F-LOCATION-001~003 · F-GALLERY-001 · F-FORM-001~003 · F-SEARCH-001~003 · F-PAGE-001/002 |
| 코드 | `bakerydemo/static/css/main.css`, `bakerydemo/static/js/*`, `bakerydemo/templates/**`, 문서 |
| 테스트 ID | `T-NAV-009-INT-001~003` · `T-NAV-002-FUNC-001` · `T-NAV-003-FUNC-001` · 그리고 영향 분석이 고르는 전체(템플릿·CSS는 대부분의 기능에 걸림) |
| 하네스 명령 | `python3 tools/harness.py impact --base roadmap/s5-start` · `run --base roadmap/s5-start` · `gate` |
| 위험·대응 | 시각 차이를 단언으로 못 잡음 → 점검표로 사람이 확인, 판정 근거(스크린샷·측정값)를 기록 · 정적 파일 해시 변경 → 정적 파일 수집 후 확인 |

### 3.1 S5 점검표 (실행 시 채움)

| # | 항목 | 폭 | 원본 | 현행 | 판정 |
|---|---|---|---|---|---|
| 1 | 햄버거 메뉴 열기/닫기(`aria-expanded`) | 500 / 767 | | | |
| 2 | 이동 경로 높이 | 500 / 600 / 767 = 0, 768+ = 37px | | | |
| 3 | 하위 메뉴(드롭다운) 열기·바깥 클릭 닫기 | 1200 | | | |
| 4 | 페이지네이션 숨김(`nav[role=pagination]`) | 767 이하 | | | |
| 5 | 홈 히어로·카드 간격과 제목 크기 | 1200 / 500 | | | |
| 6 | 위치 상세의 영업시간 표시 | 1200 | | | |
| 7 | 갤러리 이미지 격자 | 1200 / 500 | | | |
| 8 | 문의 폼 필드·오류 표시 | 1200 | | | |

## 4. 기록 서식 (단계마다 `docs/reviews/STAGE_REVIEWS.md`에 추가)

### 4.1 실행 기록

```markdown
### S{N}-EXEC — {YYYY-MM-DD}
- 시작: tag `roadmap/s{N}-start` = {commit}
- 담당: {이름 또는 에이전트}
- 영향 분석(시작 시): `impact` 결과 요약 — 변경 파일 {n}, 기능 {목록}, 선별 테스트 {n}/{전체}
- 작업 내용: {커밋 목록: 해시 + 제목}
- 바꾼 파일: {경로 목록}
- 결정 사항: {결정 ID · 내용 · 승인자 · 날짜}
- 예상과 달랐던 점: {없으면 "없음"}
- 건드리지 않은 것 확인: bakerydemodb {체크섬 동일/해당 없음}, media {동일}
```

### 4.2 검증 기록

```markdown
### S{N}-VERIFY — {YYYY-MM-DD}
| 명령 | 결과 | 비고 |
|---|---|---|
| `harness.py impact --base roadmap/s{N}-start` | {요약} | |
| `harness.py run --base roadmap/s{N}-start` | {n}개 통과 / {n}개 실패 | |
| `harness.py validate --strict` | 오류 {n} / 경고 {n} | |
| `harness.py gate` | PASS / FAIL (단계별: registry · check · migrations · 전체 회귀 · 자체 테스트) | |
- 전후 비교(테스트 ID별 통과 여부): {차이 0 / 차이 목록}
- 완료 기준 대조: (1) {충족/미충족 + 근거} (2) … 
- 수동 확인: {항목 · 방법 · 결과}
```

### 4.3 검토 기록

```markdown
### S{N}-REVIEW — {YYYY-MM-DD}
- 검토자: {이름}
- 단언·기대값 변경: {없음 / 목록 + 승인 근거}
- 매핑 점검: 레지스트리 `code` 목록이 이번 변경을 반영했는가 {예/아니오}
- 열린 항목: {S-nn 결정 대기, 미확인(❓), 미해소 경고}
- 다음 단계 영향: {없음 / 설명}
- 판정: 승인 / 조건부(조건: …) / 반려(사유: …)
- 서명: {이름} {날짜}
```

## 5. 부록

### 5.1 의심 동작 결정표 (S2·S4에서 사람이 채움)

| 번호 | 내용(요약) | 결정 | 근거·승인 | 반영 단계 |
|---|---|---|---|---|
| S-01 | 같은 요일 영업시간 행 중복 시 위치 상세 500 | 결정 대기 | | S2 |
| S-02 | `is_open`이 `closed`를 무시 | 결정 대기 | | S2 |
| S-03 | 좌표 형식 검증 부족 | 결정 대기 | | S2 |
| S-04~S-06 | 태그 보관함 컨텍스트 · 301 · 대소문자 | 결정 대기 | | S2 |
| S-07 | 검색 결과 `search_description`의 `\|safe` | 결정 대기 | | S2 |
| S-09 | 문의 제출 후 새로고침 재제출 | 결정 대기 | | S2 |
| S-10 · S-12~S-14 · S-19 | 지도 키 · Site 호스트 · 메일/기본 URL · `ALLOWED_HOSTS` · 예제 비밀번호 | 결정 대기 | | S4 |
| S-15~S-22 | 정렬 · 권한 · 테스트 이름 · API 필드 등 | 결정 대기 | | S2 |

원문과 재현 방법은 `FEATURE_CHECKLIST.md` §6.

### 5.2 단계 간 의존

S1 → S2: S2의 새 테스트가 S1의 Factory·도우미를 쓴다.  S2 → S3: S3은 S2가 만든 OPS-004 이주 점검 테스트의 틀을 쓴다.  S3 → S4: 운영 설정 변경은 이주된 DB 구조를 전제로 한다.  S4 → S5: 최종 컨테이너·설정이 확정된 뒤에 마지막 시각 확인을 한다.

### 5.3 되돌리기

각 단계는 `roadmap/sN-start` 태그에서 `git diff`로 전체 변경을 볼 수 있다. 문제가 생기면 단계 안의 커밋 단위로 되돌린다(이미 푸시한 이력은 사용자 승인 없이 다시 쓰지 않는다).
