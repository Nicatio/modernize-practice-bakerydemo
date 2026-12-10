# bakerydemo 현대화 하네스

## 목표
2022년 원본(`legacy-start`: Wagtail 2.16 · Django 4.0 · Python 3.10 · jQuery 1.12 · Bootstrap 3.3)을
**Wagtail 8.1 · Django 6 · Python 3.12 · 현행 프런트**로 올린다. 방문자·편집자가 쓰는 기능은 그대로 둔다.

## 기능 보존의 정의
`bakerydemo/tests/`의 테스트가 기능 목록이다(공개 페이지 · 검색 · 블로그 태그 · 빵 목록 · 위치 · 갤러리 · 문의 폼 · REST API · 관리자 화면).
올리는 동안 이 테스트가 **기대값 수정 없이** 통과해야 한다.

## 검증 기준 (지킬 것)
- 테스트를 고쳐서 통과시키지 않는다. 기대값 변경이 정말 필요하면 멈추고, 무엇이 왜 바뀌는지 사람에게 먼저 보고해 승인받는다(예: 관리자 modeladmin 주소가 판 변경으로 바뀌는 경우).
- 코드나 설정을 바꾼 뒤 완료를 말하기 전에 실행한다: `.venv/bin/python manage.py check` · `makemigrations --check --dry-run` · `test bakerydemo.tests`.
- 판을 올릴 때마다 deprecation 경고를 `-W error::DeprecationWarning`류로 확인하고, 남기면 문서에 적는다.
- 동작을 확인하지 않은 것은 확인했다고 쓰지 않는다. 릴리스 노트·지원 판 조합은 공식 문서(docs.wagtail.org · docs.djangoproject.com)로 확인하고 기억으로 답하지 않는다.

## 작업 규칙
- 작업 브랜치: `main`. 변경이 생길 때마다 의미 단위로 커밋한다(요청받음). 푸시는 사용자가 요청할 때만 `origin`(Nicatio/modernize-practice-bakerydemo)으로 한다. 이미 푸시한 이력을 다시 쓰는 강제 푸시는 사용자 승인 뒤에만.
- 커밋 제목은 영문으로 수행한 작업만 한 줄로 적는다(설명은 본문이나 문서에). 판 올림은 판마다 따로 커밋한다(의존성 · 코드 · 테스트 · 문서 분리).
- 판을 여럿 거치면 한 판씩: 올리기 → 테스트 통과 → 커밋 → 사람에게 보고 → 다음 판.
- 불필요한 정리(포맷 · 린트)는 하지 않는다. 업그레이드에 필요한 변경만.
- 건드리지 않는다: `bakerydemodb`(작업 DB) · `bakerydemo/media/`. DB를 바꿔야 하면 사본으로 먼저 시험한다. `base/fixtures/bakerydemo.json`은 업그레이드로 모델 이름·필드가 바뀔 때만 그 부분만 고친다(어디를 왜 고쳤는지 커밋 메시지에 적는다).
- **서버를 띄워 화면을 볼 때도 `bakerydemodb`가 아니라 사본을 쓴다.** 검색 화면(`/search/`)은 요청마다 검색어와 조회수를 DB에 기록하고, 로그인·문의 제출도 쓰기를 일으킨다.
- **DB는 판을 건너뛰어 migrate하지 않는다.** 기존 DB는 판마다 그 판에서 `migrate`한다. 특히 Wagtail 6.0은 `Query` 복사 마이그레이션이 no-op이라, 5.2에서 migrate하지 않은 DB는 검색 기록이 사라진다(사본으로 확인함).
- 키트 밖 파일 · 전역 설정 · 시스템 Python은 바꾸지 않는다. 서버는 127.0.0.1에만 띄운다(0.0.0.0 금지). 내가 띄운 서버는 내가 끈다.
- 새 판의 가상환경은 키트의 Python(`../.tools/python/…` 3.12.16)과 uv(`../setup/kituv.py`)로 만든다.

## 테스트·ID 표준 (상세: `docs/TEST_STANDARDS.md`, 용어: `docs/traceability/glossary.json`)
- 기능 ID `F-{DOMAIN}-{NNN}`, 테스트 ID `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`. DOMAIN·TYPE은 용어 사전에 있는 것만 쓰고, 새로 필요하면 사전을 먼저 고쳐 별도 커밋으로 올린 뒤 사람에게 승인받는다.
- ID는 리팩터링·파일 이동·함수명 변경에도 바꾸지 않고, 삭제 시 `retired`로 남기며, 삭제된 ID를 재사용하지 않는다.
- 모든 테스트는 대상 기능 ID를 밝히고(`@covers`), 여러 기능이면 매핑 파일에도 다대다로 기록한다. 기능·테스트를 바꾸면 같은 커밋에서 매핑을 고친다.
- 기능 테스트는 Given–When–Then 주석 3구간, 외부에서 보이는 결과만 단언한다.
- 데이터는 `SiteTestCase`(기반선) + Factory(변형)로, 같은 흐름의 입력 변형은 케이스 표(Parameterized)로 늘린다. 새 의존성은 추가하지 않는다.
- 매핑은 `docs/traceability/registry.json`(사용법: `docs/traceability/README.md`). 코드·테스트를 바꾸기 전후에 `python3 tools/harness.py impact`로 영향 범위를 보고, 선별 실행은 `harness.py run`. 영향 범위를 확정할 수 없으면 도구가 전체 회귀를 고른다. **병합 전에는 항상 `harness.py gate`(전체 회귀 포함).**
- 새 테스트를 쓰기 전에 기존 Fixture·Factory·단언 도우미를 먼저 찾아 재사용한다. 중복 구현은 리뷰에서 지적한다.

## 명령 모음
- 현행 환경은 `.venv-312`(Python 3.12.16, `requirements/lock-2026.txt`로 재현). 원본 환경 `.venv`(Python 3.10 · Wagtail 2.16)는 기준선 비교용으로 남겨 둔다.
- 테스트: `.venv-312/bin/python manage.py test bakerydemo.tests`
- 서버: `.venv-312/bin/python manage.py runserver 127.0.0.1:8040`
- 재설치: `python3 ../setup/kituv.py venv .venv-312 --python <키트 3.12>` 후 `python3 ../setup/kituv.py pip install -p .venv-312 -r requirements/lock-2026.txt`
- 설정: `bakerydemo.settings.dev`(manage.py 기본)
