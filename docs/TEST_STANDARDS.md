# 테스트 표준

기능 중심 테스트를 쓰고 늘릴 때 따르는 공통 기준이다. 규칙의 원문은 `CLAUDE.md`(요약)와 이 문서(상세)이고, 용어는 `docs/traceability/glossary.json`(기계가 읽는 용어 사전)이 정한다.

적용 시점: 이 문서는 기준만 정의한다. 기존 37+1개 테스트(`bakerydemo/tests/`)는 `docs/FEATURE_CHECKLIST.md`와 `docs/traceability/`가 만들어진 뒤의 단계에서 이 기준으로 옮긴다. 옮기는 동안에도 단언(기대값)은 바꾸지 않고, 옮기기 전후의 통과 여부를 비교한다.

## 1. 기술 스택에 맞춘 선택

| 항목 | 이 프로젝트의 사실 | 기준 |
|---|---|---|
| 러너 | Django 6.1 `manage.py test`(unittest). pytest·factory_boy·parameterized 미설치 | 새 의존성을 추가하지 않는다. 표준 라이브러리와 Django·Wagtail 기능만 쓴다 |
| 기반 클래스 | `tests/base_case.py`의 `SiteTestCase`(예제 데이터를 클래스당 1회 적재, 테스트마다 롤백) | 모든 기능 테스트는 이를 상속한다 |
| 외부 접속 | 없음(SQLite, 임시 미디어 폴더) | 네트워크·실제 `bakerydemodb`·`bakerydemo/media/`를 쓰지 않는다 |
| 검증 관점 | 사용자가 보는 HTTP 응답, 렌더된 내용, 저장된 데이터, 보낸 메일 | 내부 함수·템플릿 변수 이름·쿼리 수를 단언하지 않는다(PERF 유형은 예외) |

## 2. ID 규칙

| 대상 | 형식 | 예 |
|---|---|---|
| 기능 | `F-{DOMAIN}-{NNN}` | `F-BREAD-002` |
| 테스트 | `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}` | `T-BREAD-002-FUNC-003` |

- DOMAIN: 영문 대문자 2~8자. 허용 값은 용어 사전의 `domains`(HOME NAV PAGE BREAD BLOG LOCATION GALLERY SEARCH FORM API ADMIN OPS). NNN: 0 채움 3자리.
- TYPE: 용어 사전의 `test_types`(FUNC INT REG SEC PERF).
- 테스트 ID 안의 `{DOMAIN}-{NNN}`은 **만들 때의 주 대상 기능**이다. 이후 매핑이 바뀌어도 ID는 바꾸지 않는다. 실제 검증 대상은 매핑 파일이 정한다.
- 새 DOMAIN·TYPE이 필요하면 용어 사전을 먼저 고쳐 별도 커밋으로 올리고, 사람이 승인한다.
- 일련번호는 같은 접두사 안에서 순서대로 올린다(번호를 건너뛰어도 되지만 되돌리지 않는다).
- **영속성**: 파일 이동·함수명 변경·리팩터링에도 ID를 유지한다. 지울 때는 레지스트리에서 `status: "retired"`로 바꾸고 기록은 남긴다. **삭제된 ID는 다시 쓰지 않는다**(`retired`도 중복 검사에 포함).
- 저장소 안에서 유일해야 한다. 기능 ID와 테스트 ID는 각각 레지스트리에 한 번만 나온다.

## 3. 기능–테스트 매핑

- 모든 테스트는 검증 대상 기능 ID를 코드에 밝힌다: `@covers("F-BREAD-002", "F-NAV-003")`. 테스트 ID는 `@test_id("T-BREAD-002-FUNC-003")`(또는 매개변수화 케이스의 `Case.id`)로 단다.
- 한 테스트가 여러 기능을 검증하면 다대다 관계를 `docs/traceability/`의 매핑 파일에도 따로 기록한다. **코드와 매핑 파일은 하네스가 서로 대조**한다. 어느 한쪽만 바뀌면 실패다.
- 기능·테스트를 추가·변경·삭제하면 같은 커밋에서 매핑을 고친다.
- 하네스가 자동 검증하는 항목: ID 형식 위반, 중복, 용어 사전에 없는 DOMAIN·TYPE, 기능 없는 테스트, 테스트 없는 활성 기능, 끊어진 참조, 코드 주석과 매핑 파일의 불일치, `retired` ID 재사용. (구현은 매핑 단계에서 한다.)

## 4. Given–When–Then

기능 테스트는 세 구간으로 쓰고 주석으로 구분한다.

```python
@test_id("T-BLOG-002-FUNC-001")
@covers("F-BLOG-002")
def test_tag_archive_lists_only_tagged_posts(self):
    # Given: 태그 "baking"이 붙은 글과 붙지 않은 글
    tag = factories.tag("baking"); tagged = factories.blog_post(tags=[tag]); other = factories.blog_post()
    # When: 방문자가 /blog/tags/baking/ 을 연다
    response = self.client.get("/blog/tags/baking/")
    # Then: 응답은 200이고 태그가 붙은 글만 나온다
    self.assertListsPage(response, shown=[tagged], hidden=[other])
```

- When은 한 가지 행동(보통 요청 한 번)이다. 여러 행동이면 테스트를 나눈다.
- Then은 외부에서 보이는 결과만: 상태 코드, 리다이렉트 위치, 본문 내용, 저장된 행, 보낸 메일.
- 단언 메시지(`msg=`)에 어느 기능이 깨졌는지 알 수 있는 말을 쓴다.

## 5. Fixture 기준 (환경 준비·정리)

1. **기반선 Fixture**: `SiteTestCase`가 `base/fixtures/bakerydemo.json`을 클래스당 1회 적재한다. 읽기 전용 기준 데이터다. 테스트가 이를 바꿔도 Django `TestCase`가 테스트 끝에 롤백한다.
2. **독립성**: 한 테스트가 만든 데이터에 다른 테스트가 기대지 않는다. 테스트 순서를 바꾸거나 하나만 돌려도 같은 결과여야 한다(`-k`, `--shuffle` 가능).
3. **재현성**: 현재 시각·난수·외부 서비스에 기대지 않는다. 시각이 필요하면 값을 직접 지정한다(`first_published_at=...`). 임시 미디어 폴더는 `override_settings(MEDIA_ROOT=...)`로 격리하고 프로세스 종료 시 지운다.
4. **정리**: DB는 롤백. 파일을 만드는 테스트(이미지 업로드 등)는 임시 미디어 폴더 안에서만 만든다. 메일은 Django의 `mail.outbox`로 확인한다.
5. **상태 변경 권한 구분**: 전체 테스트가 공유하는 기반선(클래스 단위 `setUpTestData`)은 읽기만 한다. 변형은 테스트 안에서 Factory로 만든다.
6. **로그인**: 편집자 화면은 `self.login_admin()` 같은 공통 도우미로 로그인한다(테스트마다 `client.login`을 반복하지 않는다).

## 6. Factory 기준 (데이터 생성)

위치는 `bakerydemo/tests/factories.py`. 외부 라이브러리 없이 함수로 만든다.

- 도메인별 함수 하나가 한 종류의 데이터를 만든다: `factories.bread(**overrides)`, `blog_post(**overrides)`, `location(**overrides)`, `form_submission(**overrides)` …
- **기본값은 유효한 상태**: 인자 없이 불러도 저장·렌더가 되는 완전한 데이터. 테스트에 필요한 속성만 `**overrides`로 바꾼다.
- **의존 관계는 Factory가 만든다**: 빵은 국가·종류·부모 목록 페이지가, 글은 부모 목록 페이지가 필요하다. 호출자가 지정하지 않으면 기반선의 기존 객체를 재사용하고, 없을 때만 새로 만든다(중복 생성 방지).
- **유일해야 하는 값**(slug, title)은 호출마다 증가하는 번호로 자동 생성한다(`f"bread-{n}"`).
- 기본값이 호출마다 달라지지 않게 한다(재현성). 번호는 프로세스 안 카운터이고, 테스트에서 값을 단언할 때는 직접 지정한다.
- Factory는 Page 트리 API(`add_child`, `save_revision().publish()`)만 쓴다. 내부 SQL로 우회하지 않는다.
- Factory 함수 자체도 하네스의 점검 대상이다: 같은 일을 하는 새 함수를 만들기 전에 기존 함수를 재사용할 수 있는지 먼저 본다.

## 7. Parameterized Testing 기준

같은 실행·검증 흐름에 입력과 기대 결과만 다를 때 쓴다.

- 케이스는 하나의 표(데이터 구조)로 관리한다. 각 행이 **자기 테스트 ID**를 가진다.

```python
CASES = [
    Case("T-SEARCH-003-FUNC-001", kind="normal",   given={"q": "bread"},  expect={"status": 200, "has_results": True}),
    Case("T-SEARCH-003-FUNC-002", kind="boundary", given={"q": ""},       expect={"status": 200, "has_results": False}),
    Case("T-SEARCH-003-FUNC-003", kind="invalid",  given={"q": "x" * 5000}, expect={"status": 200, "has_results": False}),
]

@covers("F-SEARCH-001")
def test_search_query(self):
    for case in CASES:
        with self.subTest(case.id):
            response = self.client.get("/search/", case.given)
            ...
```

- `kind`: `normal`(정상) · `boundary`(경계값) · `just_before`/`just_after`(직전·직후) · `invalid`(비정상) · `missing`(누락) · `permission`(권한) · `state`(데이터 상태).
- 실패 메시지에 케이스 ID가 나온다(`subTest`의 이름). 하나가 실패해도 나머지는 계속 실행된다.
- 케이스를 늘릴 때는 표에 행만 추가하고 새 ID를 발급한다. 실행·검증 흐름을 바꿔야 하면 별도 테스트로 나눈다.
- 흐름이 다른 케이스(검증 방식이 다름)를 한 표에 억지로 넣지 않는다.

## 8. 검증 로직 공통화

- 반복되는 단언은 `tests/assertions.py`의 도우미로 둔다: 목록에 특정 페이지가 있다/없다, 리다이렉트 대상, 폼 오류 표시, 메뉴·이동 경로 구조 …
- 도우미는 **외부에서 보이는 것**만 검사한다. 템플릿의 클래스명·공백은 단언하지 않는다(프런트 변경에 깨지지 않게). 마크업 단언이 정말 필요하면 의미 있는 속성(`href`, 역할, 텍스트)만.

## 9. 신규 테스트 작성 순서

1. `docs/FEATURE_CHECKLIST.md`에서 대상 기능과 데이터 설계를 찾는다(없으면 기능부터 추가하고 ID 발급).
2. 기존 Fixture·Factory·단언 도우미를 찾아 재사용한다. 비슷한 것이 있는데 새로 만들면 리뷰에서 지적한다.
3. Given–When–Then으로 쓰고 `@test_id`·`@covers`를 단다.
4. 같은 흐름의 변형은 케이스 표에 행으로 추가한다.
5. 매핑 파일을 고치고 하네스를 돌려 형식·중복·참조를 확인한다.
6. 영향 범위 테스트 → 최종 통합 시 전체 회귀.

## 10. 리뷰·하네스 점검 항목

- ID 형식·중복·참조(자동).
- Given–When–Then 주석 3구간 존재, 한 테스트에 `client` 요청이 여러 번인지(경고).
- 반복된 데이터 생성 코드가 Factory 밖에 새로 생겼는가.
- `tests/` 안에서 `bakerydemodb`·실제 `media/`·네트워크 접근이 없는가.
- 단언이 내부 구현(템플릿 변수명, 쿼리 수)에 묶였는가.
- 기대값을 바꾼 변경은 사람의 승인을 받았는가(CLAUDE.md 검증 기준).
