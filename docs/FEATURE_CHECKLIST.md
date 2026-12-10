# 기능 중심 체크리스트 (bakerydemo)

작성일 2026-12-10 · 대상 커밋 `main` (Wagtail 8.1 · Django 6.1 · Python 3.12)
성격: **설계 문서**. 이 문서를 만들면서 테스트 데이터·테스트 코드·소스를 만들거나 바꾸지 않았다. 나중에 Fixture·Factory·Parameterized 테스트와 기능–코드–테스트 매핑으로 옮기는 것을 전제로 한 일관된 구조로 썼다.
ID 규칙: `docs/TEST_STANDARDS.md`, 용어 사전: `docs/traceability/glossary.json`.

## 0. 읽는 법

### 0.1 근거 표시

| 표시 | 뜻 |
|---|---|
| ✅ | 2026-12-10에 `bakerydemodb`의 **복사본**(최신 판으로 migrate)에서 직접 요청·실행해 확인했다 |
| 📖 | 코드·템플릿을 읽어 얻은 사실. 실행으로는 확인하지 않았다 |
| 🧪 | 기존 테스트(`bakerydemo/tests/`)가 이미 고정하고 있다 |
| ⚠ | **기존 버그로 의심되는 동작**. 사용자에게 보이는 결과가 의도와 달라 보이지만 원본 설계 의도를 확인하지 못했다. 현대화에서 고치지 않고 현행 동작을 기록만 한다(결정은 사람) |
| ❓ | 확인하지 못했다. 데이터가 없거나 환경이 없어서 실행하지 못했다 |

### 0.1.1 실행 확인에 쓴 환경

✅ 항목은 `bakerydemodb`를 **복사한 파일**(최신 판으로 `migrate`)에 Django 테스트 클라이언트와 헤드리스 Chrome으로 요청해 얻었다. 이 문서를 만들면서 `bakerydemodb`와 `bakerydemo/media/`는 열지 않았다. **다만 이 문서 이전, 원본 서버로 기준선 화면을 잡을 때 실제 `bakerydemodb`에 검색 기록이 쌓인 것을 뒤늦게 확인했다**: 예제 데이터에 없는 검색어 4건(`bread`, `wagtail`, `icelandic`, `zzzz`)과 오늘 날짜의 조회수 행 4개(총 6회). 검색 화면이 요청마다 `Query`를 기록하기 때문이다(F-SEARCH-004). 페이지·사용자·마이그레이션 상태·문의 접수는 예제 그대로다(페이지 31, 사용자 1명 마지막 로그인 2019-04-23, 마이그레이션 185건). **이 4건은 2026-12-10에 사용자 승인으로 `bakerydemodb`에서 삭제했다**(검색어 4건과 조회수 4행, 삭제 전 백업은 작업 폴더 밖에 보관). 복사본은 삭제 전에 떠 둔 것이라 이 4건을 포함한다. 복사본에는 확인하면서 만든 데이터(검색 기록, 문의 접수 몇 건, 메뉴 표시를 켠 빵 2개)가 섞여 있어 **예제 데이터의 원래 값과 다를 수 있다**. 숫자(빵 11개, 이미지 37장 등)는 확인 전에 변경하지 않은 항목에서 읽었다. 복사본에서 만든 변경은 모두 트랜잭션을 롤백했거나 복사본에만 남는다.

### 0.2 한 기능 카드의 구성

각 기능은 같은 틀로 쓴다. 나중에 그대로 표·JSON으로 옮길 수 있다.

```
### F-XXX-NNN 기능명
목적 · 사전 조건 · 입력 · 실행 행동 · 기대 결과 · 검증 데이터(종류·구조·제약) · 현재 테스트 · 관련 코드
커버리지 표: 구분(정상/경계/직전/직후/비정상/누락/권한/상태) · 입력 · 기대 결과 · 근거 · 케이스 ID(예약)
```

- **케이스 ID(예약)**: 이 문서는 테스트 ID를 *예약*만 한다(`T-…`). 실제 발급·등록은 매핑 단계에서 한다.
- "경계 직전·직후"는 값이 바뀌는 지점이 있는 기능에만 쓴다(페이지 크기, 글자 수 제한, 영업 시각 등).
- 예시의 입력·기대 결과는 모두 **현재 예제 데이터에서 실제로 쓸 수 있는 값**이다(예제 데이터에 없는 값은 Factory로 만들 값이라고 표시).

## 1. 사이트와 실행 환경 (분석 근거)

- **구조**: Wagtail 페이지 트리 하나. `/`는 `HomePage`이고 그 아래에 목록 페이지 4개와 단일 페이지 3개가 있다. 방문자용 URL은 전부 Wagtail 라우팅(`path('', include(wagtail_urls))`)이 만들고, 별도 URL은 `/search/`, `/sitemap.xml`, `/api/v2/…`, `/admin/…`, `/documents/…`, `/django-admin/…` 뿐이다.
- **페이지 유형 9종**: HomePage, StandardPage, BreadsIndexPage/BreadPage, BlogIndexPage/BlogPage, LocationsIndexPage/LocationPage, GalleryPage, FormPage. 검색 결과는 이 중 BlogPage·BreadPage·LocationPage만 낸다(`search/views.py`).
- **사용자 역할**: 방문자(익명), 편집자 `Editors`, 중재자 `Moderators`, 슈퍼유저. 예제 데이터의 사용자는 `admin`(슈퍼유저) 하나뿐이고 그룹 두 개는 만들어져 있으나 소속 사용자는 없다. ✅
- **저장소**: SQLite(개발), PostgreSQL(운영 compose), 검색은 DB 백엔드(개발) 또는 Elasticsearch 9(운영, 환경변수로 선택).
- **외부 의존**: Google Maps 스크립트(위치 상세), 이메일 백엔드(콘솔, 운영은 `MAILERS`), 임베드(YouTube 등, `embed_block`).
- **예제 데이터**(`base/fixtures/bakerydemo.json` 적재 후, 라이브 페이지 30개): 빵 11, 위치 6, 블로그 6, 홈 1, 갤러리 1, 폼 1, 표준 1, 빵·위치·블로그 목록 각 1. 국가 25, 빵 종류 18, 재료 5, 사람 4, 푸터 문구 1, 태그 13(사용 중 8), 컬렉션 4(Root 6장, Bakeries 11장, BreadPage Images 13장, Other 7장). ✅

## 2. 기능 분류와 요약

분류 축: ① 도메인(업무 영역) ② 사용자 역할 ③ 화면 ④ 행동 ⑤ 데이터 흐름.

| 도메인 | 기능 ID | 기능 수 | 주 사용자 | 대표 화면 |
|---|---|---|---|---|
| HOME | F-HOME-001 ~ 004 | 4 | 방문자 | `/` |
| NAV | F-NAV-001 ~ 009 | 9 | 방문자 | 모든 화면의 머리·바닥, `/sitemap.xml`, 404 |
| PAGE | F-PAGE-001 ~ 003 | 3 | 방문자·편집자 | `/about/`, 본문 블록, 게시 상태 |
| BREAD | F-BREAD-001 ~ 003 | 3 | 방문자 | `/breads/`, `/breads/<slug>/` |
| BLOG | F-BLOG-001 ~ 004 | 4 | 방문자 | `/blog/`, `/blog/tags/<slug>/`, `/blog/<slug>/` |
| LOCATION | F-LOCATION-001 ~ 004 | 4 | 방문자 | `/locations/`, `/locations/<slug>/` |
| GALLERY | F-GALLERY-001 | 1 | 방문자 | `/gallery/` |
| SEARCH | F-SEARCH-001 ~ 004 | 4 | 방문자 | `/search/?q=` |
| FORM | F-FORM-001 ~ 003 | 3 | 방문자 | `/contact-us/` |
| API | F-API-001 ~ 003 | 3 | 외부 시스템 | `/api/v2/pages/`, `images/`, `documents/` |
| ADMIN | F-ADMIN-001 ~ 008 | 8 | 편집자·중재자 | `/admin/…` |
| OPS | F-OPS-001 ~ 004 | 4 | 운영자 | 명령줄, 설정, 배포 |
| **합계** | | **50** | | |

기능을 나눈 기준: **사용자가 한 번의 행동으로 관찰할 수 있는 결과 하나**. 내부 함수(`paginate`, `get_child_tags`)는 기능이 아니고 그것이 만드는 화면 동작만 기능이다.

## 3. 데이터 구축 설계 (모든 기능이 공유)

### 3.1 흐름

모든 기능은 같은 네 단계를 따른다.

```
① 초기 상태 설정      SiteTestCase: 임시 DB + 임시 MEDIA_ROOT + bakerydemo.json 적재 + update_index
      ↓
② 사전 데이터 생성    Factory: 기능이 요구하는 상태를 기반선 위에 추가·변형 (테스트마다 롤백)
      ↓
③ 입력 데이터 구성    케이스 표(Case): 요청 경로·쿼리·폼 값·로그인 사용자
      ↓
④ 기대 결과 정의      케이스 표의 expect: 상태 코드·리다이렉트·표시/비표시 대상·저장된 행·메일
```

### 3.2 계층

| 층 | 무엇 | 만드는 곳 | 변경 가능? | 재사용 |
|---|---|---|---|---|
| L0 기반선 | 예제 데이터 전체 | `SiteTestCase.setUpTestData` (클래스당 1회) | 읽기 전용 | 모든 기능 |
| L1 사용자 | 익명, `admin`, 편집자, 중재자, 그룹 없음 사용자 | `factories.user(role=…)` | 테스트마다 생성·롤백 | ADMIN·API·FORM |
| L2 페이지 변형 | 빵·글·위치 등을 원하는 속성으로 추가 | `factories.bread()`, `blog_post()`, `location()` … | 테스트마다 | BREAD·BLOG·LOCATION·SEARCH·NAV·HOME |
| L3 연관 데이터 | 태그, 국가·종류·재료, 영업시간 행, 컬렉션·이미지, 폼 필드 | `factories.tag()`, `hours()`, `collection()` … | 테스트마다 | 위 기능 |
| L4 시간 | 현재 시각 고정 | `mock.patch("bakerydemo.locations.models.datetime")` (또는 같은 목적의 도우미) | 테스트마다 | LOCATION-004 |

### 3.3 의존 관계 (먼저 만들어야 하는 것)

```
Site/Root ─ HomePage ─┬─ BreadsIndexPage ─ BreadPage ─┬─ Country
                      │                              ├─ BreadType
                      │                              ├─ BreadIngredient (다대다)
                      │                              └─ Image ─ Collection
                      ├─ BlogIndexPage ─ BlogPage ─┬─ Tag (BlogPageTag)
                      │                           ├─ People (BlogPeopleRelationship, 최소 1명)
                      │                           └─ Image
                      ├─ LocationsIndexPage ─ LocationPage ─ LocationOperatingHours(0~7행)
                      ├─ GalleryPage ─ Collection ─ Image(0~n)
                      ├─ FormPage ─ FormField(5개)
                      └─ StandardPage(about)
User ─ Group(Editors | Moderators) ─ GroupPagePermission / GroupCollectionPermission
FooterText(1행)  ·  Query(검색 기록)  ·  FormSubmission(폼 제출 기록)
```

### 3.4 Factory 목록 (추후 `tests/factories.py`에 둘 것)

| 함수 | 기본값(유효한 최소 상태) | 주로 덮어쓰는 속성 | 의존(없으면 재사용 또는 생성) |
|---|---|---|---|
| `bread(**kw)` | title `bread-{n}`, 공개, introduction 비어 있음 | `origin`, `bread_type`, `ingredients`, `first_published_at`, `live` | BreadsIndexPage, Country, BreadType |
| `blog_post(**kw)` | title `post-{n}`, 공개, 저자 1명 | `date_published`, `tags`, `authors`, `introduction`, `live` | BlogIndexPage, People |
| `tag(name)` | slug는 이름에서 생성 | `name` | — |
| `location(**kw)` | title `loc-{n}`, 주소·`lat_long` 유효 | `lat_long`, `address`, `hours` | LocationsIndexPage |
| `hours(location, day, open, close, closed)` | 월 08:00~18:00 | 모든 인자 | LocationPage |
| `gallery(collection, n_images)` | 이미지 0장 | `collection`, 이미지 수 | Collection, Image |
| `collection(name)` / `image(collection)` | 1×1 px PNG | `collection` | — |
| `standard_page(**kw)` | title `page-{n}` | `body`, `show_in_menus` | HomePage |
| `menu_children(parent, n)` | 부모 아래 `show_in_menus=True` 자식 n개 | `n` | 임의 페이지 |
| `user(role, **kw)` | `role` ∈ `anonymous·superuser·editor·moderator·nogroup` | `role` | Group (기반선에 있음) |
| `form_payload(**kw)` | 유효한 문의 폼 값 5개 | 필드 하나씩 | FormPage |

원칙은 `docs/TEST_STANDARDS.md` §6(기본값은 유효, 유일 값은 자동 번호, 의존은 재사용 우선).

### 3.5 케이스 표 구조 (Parameterized)

모든 기능 카드의 커버리지 표는 아래 구조로 그대로 옮길 수 있다.

```python
Case(id="T-BREAD-002-FUNC-001", kind="boundary",
     given={"breads": 12}, when={"path": "/breads/", "query": ""},
     expect={"status": 200, "shown": 12, "pages": 1})
```

`kind` 값: `normal · boundary · just_before · just_after · invalid · missing · permission · state`.

### 3.6 커버리지 원칙

1. 정상 흐름은 반드시 한 건 이상.
2. 값이 바뀌는 곳(크기 제한, 글자 수, 영업 시각)은 **경계값, 직전, 직후** 세 건.
3. 사용자가 보낼 수 있는 모든 입력(쿼리스트링·폼)은 **누락·비정상**(빈 값, 형식 오류, 목록에 없는 값, 너무 긴 값, 특수문자)을 한 건씩.
4. 역할이 있는 화면은 역할마다 한 건(허용·거부).
5. 데이터 상태(비공개·삭제·빈 목록·연결 끊김)는 상태마다 한 건.
6. 근거 표시 ✅가 없는 기대 결과는 **구현 단계에서 먼저 현재 동작을 실행해 확인**한 뒤 확정한다(추측으로 기대값을 쓰지 않는다).

---

## 4. 기능 카드

공통 표기: 경로는 예제 데이터의 실제 URL이다(예: `/breads/black-bread/`, `/blog/wild-yeast/`). 케이스 ID는 `T-…` 형식으로 **예약**한 값이다.

### 4.1 HOME — 홈 페이지

기반 데이터: `HomePage`(제목 "Welcome to the Wagtail Bakery!"), 영웅 문구, CTA "Learn more about Wagtail" → About, 홍보 영역, 섹션 3개(Breads·Locations·Blog). 📖 `base/models.py`, `templates/base/home_page.html`

#### F-HOME-001 영웅 영역(이미지·문구·CTA 링크)
- **목적** 방문자가 사이트 첫 화면에서 사이트의 성격과 다음 행동(CTA)을 본다.
- **사전 조건** 홈 페이지가 공개 상태. `hero_text`, `hero_cta`는 필수 필드.
- **입력** `GET /`
- **행동** 홈 페이지를 연다.
- **기대 결과** 200. 영웅 문구와 CTA 문구가 보인다. CTA 링크 페이지가 지정돼 있으면 링크가 걸리고, 없으면 문구만 보인다.
- **데이터** `HomePage`(hero_text ≤255자, hero_cta ≤255자, hero_cta_link: 페이지 FK·null 가능, image: FK·null 가능).
- **현재 테스트** 🧪 `test_home_page`(문구만)
- **관련 코드** `base/models.py:HomePage`, `templates/base/home_page.html`, `base/include/header-hero.html`

| 구분 | 입력(데이터 → 요청) | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 → `GET /` | 200, "Welcome to the Wagtail Bakery!", "Learn more about Wagtail", About 링크 | ✅🧪 | T-HOME-001-FUNC-001 |
| 상태 | `hero_cta_link=None` → `GET /` | 200, CTA 문구는 그대로 보이고 링크만 없다 | ✅ | T-HOME-001-FUNC-002 |
| 상태 | `image=None` | 200, 영웅 영역이 이미지 없이 보인다 | ❓(이미지 없는 홈은 실행하지 않음) | T-HOME-001-FUNC-003 |
| 경계 | `hero_text` 255자 → `GET /` | 200, 잘리거나 깨지지 않는다 | ❓ | T-HOME-001-FUNC-004 |

선정 근거: CTA 링크는 "있음/없음" 두 분기가 템플릿에 있어(`{% if page.hero_cta_link %}`) 분기마다 한 건. 글자 수 경계는 DB 필드 한도(255)가 만드는 유일한 경계라 한 건.

#### F-HOME-002 홍보(Promo) 영역
- **목적** 홍보 이미지·제목·본문을 보여 준다. 셋 중 하나라도 있을 때만 영역이 나온다.
- **입력** `GET /` · **기대 결과** 200. 셋이 모두 비어 있으면 영역이 나오지 않고 오류도 없다.
- **데이터** `promo_image`(FK·null), `promo_title`(≤255, 빈 값 가능), `promo_text`(리치 텍스트·null 가능).
- **현재 테스트** 없음(홈 문구만 확인)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | 홍보 제목 "Our most excellent bread" 표시 | ✅(화면 비교) | T-HOME-002-FUNC-001 |
| 상태 | 셋 모두 비움 → `GET /` | 200, 영역 없음 | ✅ | T-HOME-002-FUNC-002 |
| 상태 | 제목만 있음 | 200, 제목만 보임 | 📖 | T-HOME-002-FUNC-003 |
| 비정상 | `promo_text`에 `<script>` 입력(리치 텍스트) | 위험한 태그가 제거되어 출력 | ❓ | T-HOME-002-SEC-001 |

#### F-HOME-003 홈 본문(StreamField)
- **목적** 편집자가 넣은 본문 블록을 순서대로 보여 준다. 비어 있으면 영역이 없다.
- **입력** `GET /` · **기대 결과** 200, 블록 순서대로 렌더(§4.3 F-PAGE-002와 같은 블록).
- **현재 테스트** `test_every_live_page_renders`가 홈 렌더만 확인 🧪

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | 200, 본문 있음 | 🧪 | T-HOME-003-FUNC-001 |
| 상태 | 본문 비움 | 200, 본문 영역 없음 | 📖 | T-HOME-003-FUNC-002 |

#### F-HOME-004 추천 섹션 3개(Breads · Locations · Blog)
- **목적** 지정한 섹션 페이지의 자식 페이지를 홈에 카드로 보여 준다. 섹션 1은 최대 4개, 섹션 2는 3개, 섹션 3은 6개.
- **입력** `GET /` · **기대 결과** 각 섹션은 제목과 자식 카드. 섹션이 지정되지 않으면 그 섹션은 나오지 않는다.
- **데이터** `featured_section_N`(페이지 FK·null), `featured_section_N_title`(≤255). 자식은 공개(live)된 것만(`children()` = live).
- **현재 테스트** 없음

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로(자식 11·6·6개) | 섹션 1은 4개, 섹션 2는 3개, 섹션 3은 6개 카드 | 📖(예제에서 개수 실행 확인 못함) | T-HOME-004-FUNC-001 |
| 직전 | 섹션 1의 공개 자식 3개 | 3개 표시 | 📖 | T-HOME-004-FUNC-002 |
| 경계 | 섹션 1의 공개 자식 4개 | 4개 표시 | 📖 | T-HOME-004-FUNC-003 |
| 직후 | 섹션 1의 공개 자식 5개 | 4개만 표시(5번째 숨김) | 📖 | T-HOME-004-FUNC-004 |
| 상태 | 섹션 3개 모두 `None`, 홍보도 비움 | 200, 섹션 영역 없음 | ✅ | T-HOME-004-FUNC-005 |
| 상태 | 섹션 자식이 모두 비공개 | 200, 제목만 있고 카드 없음(또는 영역 비표시) | ❓ | T-HOME-004-FUNC-006 |

선정 근거: 슬라이스 한도 3종(4·3·6)이 코드에 하드코딩이라 경계 직전·경계·직후가 의미 있다. 한도가 다른 섹션마다 같은 흐름이므로 케이스 표(섹션 번호, 한도)로 매개변수화한다.

---

### 4.2 NAV — 내비게이션과 공통 레이아웃

모든 공개 페이지에 적용된다(`templates/base.html`, `includes/*`, `base/templatetags/navigation_tags.py`).

#### F-NAV-001 상단 메뉴
- **목적** 홈의 자식 중 "메뉴에 표시"가 켜진 공개 페이지를 메뉴로 보여 준다. 현재 위치의 메뉴 항목은 강조(`active`)된다.
- **사전 조건** 페이지 `show_in_menus=True`, 공개.
- **입력** 임의의 공개 페이지 요청.
- **기대 결과** 예제 데이터: `/breads/`, `/locations/`, `/blog/`, `/gallery/`, `/contact-us/`, `/about/` 6개가 이 순서로 나온다. ✅ 현재 URL이 항목 URL로 시작하면 그 항목에 `active`가 붙는다(예: `/breads/bagel/` → Breads).
- **현재 테스트** 🧪 `test_main_menu_links_to_top_sections`(링크 존재만, 순서·강조는 없음)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `GET /` | 링크 6개(순서 위와 같음) | ✅🧪 | T-NAV-001-FUNC-001 |
| 정상 | `GET /breads/black-bread/` | Breads 항목만 `active` | ✅ | T-NAV-001-FUNC-002 |
| 상태 | 홈 `GET /` | 어느 항목도 `active` 아님 | ✅ | T-NAV-001-FUNC-003 |
| 상태 | `/about/`의 `show_in_menus=False` | 메뉴에서 About 사라짐 | 📖 | T-NAV-001-FUNC-004 |
| 상태 | `/about/` 비공개 | 메뉴에서 사라지고 URL은 404 | 📖(비공개 일반 규칙은 ✅, F-PAGE-003) | T-NAV-001-FUNC-005 |
| 상태 | 검색 `/search/` 페이지 | 어느 항목도 `active` 아님(페이지가 아님) | ✅ | T-NAV-001-FUNC-006 |
| 경계 | 메뉴 항목 이름에 공백이 있는 항목("Contact Us") | CSS 클래스가 `contactus`로 정규화 | ✅ | T-NAV-001-FUNC-007 |

#### F-NAV-002 하위 메뉴(드롭다운)
- **목적** 메뉴 항목의 자식 중 "메뉴에 표시"인 공개 페이지가 있으면 그 항목에 하위 메뉴가 생긴다.
- **입력** 부모에 `show_in_menus` 자식 2개(예: Arepa, Bagel)를 둔 상태에서 `GET /`
- **기대 결과** 부모 링크는 그대로 이동, 캐럿(▾)을 누르면 목록이 열린다. 바깥을 누르면 닫힌다. 링크는 `/breads/arepa/`, `/breads/bagel/` 순서. ✅ 원본·현행 헤드리스 Chrome 비교로 동작 동일.
- **데이터** 예제 데이터에는 하위 메뉴가 없다 → 자식 두 개를 `show_in_menus=True`로 바꾸는 Factory 필요(`menu_children`).
- **현재 테스트** 🧪 `test_main_menu_shows_child_pages_in_a_dropdown`(서버 렌더 마크업만; 클릭 동작은 브라우저 확인)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 자식 2개 | 목록 2개, 링크 순서 고정 | ✅🧪 | T-NAV-002-FUNC-001 |
| 경계 | 자식 1개 | 목록 1개 | 📖 | T-NAV-002-FUNC-002 |
| 상태 | 자식 0개 | 하위 메뉴 없음, 캐럿 없음 | ✅ | T-NAV-002-FUNC-003 |
| 상태 | 자식 중 비공개 1개 | 그 자식은 목록에서 빠짐 | 📖 | T-NAV-002-FUNC-004 |
| 상태 | 열림·닫힘(클릭) | 처음 닫힘 → 캐럿 클릭 시 열림 → 바깥 클릭 시 닫힘 | ✅(브라우저, 자동 테스트 아님) | T-NAV-002-INT-001 |

#### F-NAV-003 이동 경로(Breadcrumbs)
- **목적** 방문자에게 현재 페이지의 상위 경로를 보여 준다. 홈(깊이 2 이하)에서는 보이지 않는다.
- **입력** 페이지 요청 · **기대 결과** 홈 아이콘 + 조상 페이지 + 현재 페이지.
- **현재 테스트** 🧪 `test_inner_page_has_breadcrumbs_and_footer`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `GET /breads/bagel/` | `Breads › Bagel` | ✅🧪 | T-NAV-003-FUNC-001 |
| 경계 | `GET /breads/` (깊이 3) | `Breads` 한 칸 | ✅ | T-NAV-003-FUNC-002 |
| 경계 | `GET /` (홈, 깊이 2) | 이동 경로 없음 | ✅ | T-NAV-003-FUNC-003 |
| 상태 | `GET /search/` (페이지 아님) | 이동 경로 없음 | ✅ | T-NAV-003-FUNC-004 |
| 상태 | `GET /blog/tags/baking/` | 이동 경로 **없음**, `<title>`에 페이지 이름 없음 ⚠ | ✅ | T-NAV-003-REG-001 |
| 상태 | 768px 미만 화면 | 이동 경로 띠가 숨겨진다 | ✅(CSS 폭 비교, 자동 테스트 아님) | T-NAV-003-INT-001 |

⚠ **태그 보관함은 페이지 컨텍스트 없이 렌더**된다(`BlogIndexPage.tag_archive`가 `render(request, template, {"tag", "posts"})`만 넘김). 그래서 이동 경로·활성 메뉴·`<title>`이 일반 블로그 목록과 달라진다. 원본(2022)부터 같은 코드다. 의도인지 확인하지 못했으므로 **현행 동작으로 기록**하고 고치지 않는다.

#### F-NAV-004 푸터 문구
- **목적** 편집자가 관리하는 푸터 문구(스니펫 `FooterText`)를 모든 페이지 바닥에 보여 준다.
- **입력** 임의의 공개 페이지 · **기대 결과** 첫 번째 `FooterText.body` 표시. 없으면 빈 푸터(오류 없음).
- **데이터** `FooterText`(리치 텍스트 1행). 예제: "Copyright The Wagtail Bakery , 2019. All rights reserved. …" ✅
- **현재 테스트** 🧪 푸터 존재만(`test_inner_page_has_breadcrumbs_and_footer`)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | "Copyright The Wagtail Bakery" 표시 | ✅ | T-NAV-004-FUNC-001 |
| 상태 | `FooterText` 0행 | 200, 푸터 문구 없음 | 📖 | T-NAV-004-FUNC-002 |
| 상태 | 2행 이상 | 첫 행(`.first()`)만 | 📖 | T-NAV-004-FUNC-003 |

#### F-NAV-005 헤더 검색 폼
- **목적** 어느 페이지에서든 검색어를 보내 검색 결과로 이동한다.
- **입력** 검색어 `q` · **기대 결과** 폼은 `GET /search`로 `q`를 전달(경로에 끝 슬래시 없음 → `/search/`로 301 이동). ✅🧪 `test_header_search_form`
- 자세한 검색 동작은 F-SEARCH-001~004.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 모든 페이지의 헤더 | `<form action="/search" method="get">`와 입력칸 `name="q"` | 🧪 | T-NAV-005-FUNC-001 |
| 정상 | `GET /search?q=bread` | 301 → `/search/?q=bread`, 쿼리 유지 | ✅ | T-NAV-005-FUNC-002 |

#### F-NAV-006 알림 메시지 표시
- **목적** 시스템이 남긴 안내 메시지를 페이지 상단에 보여 준다. 현재 사용처는 블로그 태그 보관함의 "해당 태그의 글이 없음" 하나. ✅
- **입력** `GET /blog/tags/no_such/` 후 리다이렉트 따라가기 · **기대 결과** `/blog/`에 `There are no blog posts tagged with "no_such"`가 한 번 보이고, 새로고침하면 사라진다.
- 연계: F-BLOG-003.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 없는 태그 → `/blog/`로 | 메시지 1건 표시 | ✅ | T-NAV-006-INT-001 |
| 상태 | 메시지 표시 후 `/blog/` 재요청 | 메시지 없음 | ❓ | T-NAV-006-INT-002 |

#### F-NAV-007 없는 주소 → 404 화면
- **목적** 없는 주소는 사이트 레이아웃의 404 화면을 보여 준다.
- **입력** `GET /nope/` · **기대 결과** 404, 본문 "Page not found", 메뉴·푸터는 유지. ✅🧪 `test_unknown_url_is_404`
- 500 화면(`500.html`)은 서버 오류 때 쓰인다. 개발 서버의 `/test500/`는 `DEBUG`일 때만 있다.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/nope/` | 404, "Page not found" | ✅🧪 | T-NAV-007-FUNC-001 |
| 비정상 | `/breads/nope/` | 404 | ✅ | T-NAV-007-FUNC-002 |
| 비정상 | `/search/extra/` | 404 | ✅ | T-NAV-007-FUNC-003 |
| 비정상 | `/blog/tags/a%20b/`, `/blog/tags/%E2%9C%93/` (허용되지 않는 문자) | 404 | ✅ | T-NAV-007-FUNC-004 |
| 비정상 | `/admin/nope/` (익명) | 로그인으로 302(404 아님) | ✅ | T-NAV-007-SEC-001 |
| 상태 | 서버 오류 | 500 화면 | ❓(개발 모드의 `/test500/`는 확인하지 않음) | T-NAV-007-FUNC-005 |

#### F-NAV-008 사이트맵
- **목적** 검색엔진용으로 공개된 모든 페이지의 URL을 `sitemap.xml`로 낸다.
- **입력** `GET /sitemap.xml` · **기대 결과** 200, XML, `<loc>` = 공개 페이지 수(루트 제외 30개). 비공개 페이지는 없다. ✅🧪 `test_sitemap_lists_every_live_page`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | `<loc>` 30개 = 공개 페이지 수 | ✅🧪 | T-NAV-008-FUNC-001 |
| 상태 | 빵 1개 비공개 | 29개, 그 URL 없음 | ✅ | T-NAV-008-FUNC-002 |
| 상태 | 새 빵 공개 추가 | 31개 | 📖 | T-NAV-008-FUNC-003 |

#### F-NAV-009 반응형 레이아웃(좁은 화면)
- **목적** 좁은 화면에서 메뉴가 햄버거로 접히고, 이동 경로·페이지 번호 띠는 숨는다(768px 기준).
- **입력** 브라우저 폭 변경 · **기대 결과** 767px 이하: 메뉴 닫힘 + 햄버거 보임 → 클릭하면 열리고 `aria-expanded=true` → 다시 클릭하면 닫힌다. 768px 이상: 메뉴가 항상 보인다. ✅(헤드리스 Chrome)
- 자동화는 브라우저 테스트가 필요해서 **현재 테스트에는 없다**. 서버 렌더만으로는 확인할 수 없는 기능이라는 점이 특징.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 직전 | 폭 767px | 메뉴 닫힘, 햄버거 보임, 이동 경로 높이 0 | ✅ | T-NAV-009-INT-001 |
| 경계 | 폭 768px | 메뉴 보임, 햄버거 없음, 이동 경로 보임 | ✅ | T-NAV-009-INT-002 |
| 상태 | 햄버거 2회 클릭(767px) | 열림 → 닫힘, `aria-expanded` true → false | ✅ | T-NAV-009-INT-003 |

---

### 4.3 PAGE — 표준 페이지와 공통 본문

#### F-PAGE-001 표준 페이지(About)
- **목적** 제목·소개·이미지·본문만 있는 일반 페이지를 보여 준다.
- **입력** `GET /about/` · **기대 결과** 200, 제목 "About", 소개 문구, 본문 블록.
- **현재 테스트** 🧪 `test_every_live_page_renders`(렌더만)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/about/` | 200, 제목 "About" | ✅🧪 | T-PAGE-001-FUNC-001 |
| 상태 | `introduction`, `body`, `image` 모두 비움 | 200, 제목만 | ❓ | T-PAGE-001-FUNC-002 |
| 상태 | 새 표준 페이지를 홈 아래 공개 | `/new-page/` 200, 메뉴에는 `show_in_menus`일 때만 | 📖 | T-PAGE-001-FUNC-003 |

#### F-PAGE-002 본문 블록(StreamField) 5종
- **목적** 편집자가 넣은 블록을 종류별로 올바르게 보여 준다: 제목(HeadingBlock, 크기 선택), 문단(리치 텍스트), 이미지(캡션·속성), 인용문(BlockQuote), 임베드(URL).
- **사용처** StandardPage, BreadPage, BlogPage, LocationPage, GalleryPage, FormPage, HomePage의 `body` 7곳.
- **입력** 블록이 든 본문 · **기대 결과** 블록마다 해당 템플릿으로 렌더, 순서 유지.
- **데이터 제약** HeadingBlock `size` ∈ 정해진 선택지(`ChoiceBlock`), 이미지 블록은 이미지 필수. 임베드는 **외부 서비스에 접속**(oEmbed) → 자동 테스트에서는 접속하지 않는 대체가 필요.
- **마이그레이션 보존** 본문 데이터는 판을 올려도 원본과 같아야 한다: 27페이지·37블록의 저장 형태가 동일 ✅(업그레이드 중 확인, `UPGRADE.md`)
- **현재 테스트** 🧪 렌더 여부만(`test_every_live_page_renders`). 블록별 표시 단언은 없다.

| 구분 | 입력(본문) | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 제목 블록(size h2, "Contrast with Molds") | `<h2>`로 표시 | ✅(화면 비교: `/blog/wild-yeast/`) | T-PAGE-002-FUNC-001 |
| 정상 | 문단 블록(굵게·링크 포함) | 서식 유지 | 📖 | T-PAGE-002-FUNC-002 |
| 정상 | 인용문(본문 + 출처) | 인용문 스타일, 출처 표시 | 📖 | T-PAGE-002-FUNC-003 |
| 정상 | 이미지 블록 | 이미지·캡션 | 📖 | T-PAGE-002-FUNC-004 |
| 정상 | 임베드(YouTube) | `<iframe>` 또는 임베드 마크업 | ❓(외부 접속 필요, 실행 안 함) | T-PAGE-002-INT-001 |
| 상태 | 본문 비어 있음 | 오류 없음 | 📖 | T-PAGE-002-FUNC-005 |
| 비정상 | 문단에 `<script>alert(1)</script>` | 스크립트 제거 | ❓ | T-PAGE-002-SEC-001 |
| 상태 | 블록 5종이 섞인 본문 | 입력 순서대로 | 📖 | T-PAGE-002-FUNC-006 |

#### F-PAGE-003 게시 상태가 공개 범위를 결정한다
- **목적** 비공개(unpublish)·초안인 페이지는 방문자에게 보이지 않는다. 공개 URL, 목록, 검색, 사이트맵, API 모두 같은 기준이다. **이것이 여러 기능을 가로지르는 핵심 연계 규칙**이다.
- **입력** 공개 페이지를 비공개로 바꾼 뒤 방문자로 요청.
- **기대 결과(Bagel 빵 기준)** ✅

| 대상 | 공개 | 비공개 |
|---|---|---|
| 상세 `/breads/bagel/` | 200 | 404 |
| 빵 목록 `/breads/` | 보임 | 안 보임 |
| 검색 `?q=bagel` | 나옴 | 안 나옴 |
| `sitemap.xml` | 있음 | 없음 |
| API `/api/v2/pages/?slug=bagel` | 1건 | 0건 |

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 상태 | 빵 1개 비공개 → 5곳 확인 | 위 표와 같음 | ✅ | T-PAGE-003-INT-001 |
| 상태 | 비공개 페이지 미리보기(익명) | `/admin/pages/<id>/view_draft/` → 로그인으로 302 | ✅ | T-PAGE-003-SEC-001 |
| 상태 | 부모(빵 목록)를 비공개 | 하위 빵 상세도 404 | ❓ | T-PAGE-003-INT-002 |
| 상태 | 예약 게시(`go_live_at` 미래) | 시각 전 404, 후 200 | ❓ | T-PAGE-003-INT-003 |

---

### 4.4 BREAD — 빵

기반 데이터: 빵 11개(slug 예: `black-bread`, `anadama-bread`, `baguette-french-stick-french-bread`), 국가 25, 종류 18, 재료 5. 목록은 `-first_published_at`(최근 게시 먼저) 순, 12개씩. 📖 `breads/models.py`

#### F-BREAD-001 빵 목록
- **목적** 공개된 모든 빵을 카드로 보여 준다. 카드에는 이미지, 이름, 원산지, 종류가 있다.
- **입력** `GET /breads/` · **기대 결과** 200, 빵 11개(전부 한 페이지), 페이지 번호 없음.
- **현재 테스트** 🧪 `test_index_lists_all_breads_on_one_page`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | 11개, 번호 표시줄 없음 | ✅🧪 | T-BREAD-001-FUNC-001 |
| 정상 | 최근 게시한 빵 하나 추가 | 목록 맨 앞에 나옴(`-first_published_at`) | 📖 | T-BREAD-001-FUNC-002 |
| 상태 | 원산지·종류가 없는 빵 | 200, 그 줄만 생략 | 📖(템플릿 `{% if bread.origin %}`) | T-BREAD-001-FUNC-003 |
| 상태 | 빵 0개 | 200, 빈 목록 | ❓ | T-BREAD-001-FUNC-004 |
| 상태 | 빵 1개 비공개 | 10개 | ✅ | T-BREAD-001-INT-001 |

⚠ 목록 정렬 기준(`first_published_at`)은 편집자가 고칠 수 없는 값이라, 빵을 수정·재게시해도 순서가 바뀌지 않는다. 의도로 보이나 확인하지 못했다.

#### F-BREAD-002 빵 목록 페이지 나누기(12개씩)
- **목적** 12개를 넘으면 페이지 번호로 나눈다. 잘못된 번호는 오류 대신 가까운 페이지로 보낸다.
- **입력** `GET /breads/?page=N` · **기대 결과** 항상 200. 숫자가 아니면 1쪽, 범위를 넘으면 마지막 쪽.
- **현재 테스트** 🧪 `test_pagination_edge_cases_still_render`(200 여부만). 예제 데이터는 빵 11개라 **경계(12·13개)를 실행하지 못했다** ❓. Factory로 빵을 늘려야 한다.

| 구분 | 입력(빵 수, 쿼리) | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 직전 | 11개, `?page=1` | 11개, 번호 없음 | ✅ | T-BREAD-002-FUNC-001 |
| 경계 | 12개, `?page=1` | 12개, 번호 없음(쪽 1개) | 📖 | T-BREAD-002-FUNC-002 |
| 직후 | 13개, `?page=1` | 12개 + 번호 표시줄(1,2) | 📖 | T-BREAD-002-FUNC-003 |
| 정상 | 13개, `?page=2` | 1개 | 📖 | T-BREAD-002-FUNC-004 |
| 비정상 | 13개, `?page=3` | 마지막 쪽(2쪽)과 같음 | 📖 | T-BREAD-002-FUNC-005 |
| 비정상 | `?page=0`, `-1`, `abc`, `1.5`, `999` (11개) | 모두 200, 1쪽 | ✅ | T-BREAD-002-FUNC-006 |
| 누락 | `?page=`(빈 값) | 200, 1쪽 | ❓ | T-BREAD-002-FUNC-007 |

선정 근거: 페이지 크기 12가 코드에 있으므로 11·12·13이 경계 삼종. 입력 5종은 같은 흐름이라 케이스 표 한 건에 값만 늘린다.

#### F-BREAD-003 빵 상세
- **목적** 빵의 소개, 이미지, 원산지, 종류, 재료, 본문을 보여 준다.
- **입력** `GET /breads/black-bread/` · **기대 결과** 200, 제목, 소개, 원산지·종류·재료(있을 때), 본문, 이동 경로.
- **현재 테스트** 🧪 `test_bread_detail_shows_origin_type_and_ingredients`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/breads/black-bread/` | 200, "Black bread", 원산지·종류 | ✅🧪 | T-BREAD-003-FUNC-001 |
| 상태 | 재료가 여럿 | 재료가 모두 나열 | 🧪 | T-BREAD-003-FUNC-002 |
| 상태 | 재료·원산지·종류 모두 없음 | 200, 그 항목 생략 | 📖 | T-BREAD-003-FUNC-003 |
| 상태 | `introduction` 비움 | 200, 소개 생략 | 📖 | T-BREAD-003-FUNC-004 |
| 비정상 | `/breads/nope/` | 404 | ✅ | T-BREAD-003-FUNC-005 |
| 상태 | 원산지 국가를 삭제 | `origin`이 비워지고 상세는 200(`SET_NULL`) | 📖 | T-BREAD-003-INT-001 |
| 경계 | 원산지 문자열에 줄바꿈("India (Kerala)\nSri Lanka") | 200, 줄바꿈이 화면에서 처리됨 | ✅(데이터 존재, 화면 표시는 확인 못함) | T-BREAD-003-FUNC-006 |

---

### 4.5 BLOG — 블로그

기반 데이터: 글 6개(slug `wild-yeast`, `bread-circuses`, `icelandic-baking`, `joy-baking-soda`, `sliced-bread`, `desserts-benefits`), 저자(People) 4명, 태그 13개 중 8개가 글에 사용. 📖 `blog/models.py`

#### F-BLOG-001 블로그 목록
- **목적** 공개된 글을 `date_published` 최신 순으로 카드로 보여 준다(이미지·제목·소개 15단어·날짜·저자).
- **입력** `GET /blog/` · **기대 결과** 글 6개, 순서: Icelandic Baking Show(2019-03-21) → Desserts with Benefits(02-24) → Bread and Circuses(02-14) → Joy of (Baking) Soda(02-08) → Sliced Bread(02-02) → Wild Yeast(01-12). ✅
- **현재 테스트** 🧪 `test_posts_listed_newest_first`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | 위 순서 6개 | ✅🧪 | T-BLOG-001-FUNC-001 |
| 상태 | 글 1개 비공개 | 5개 | 📖(일반 규칙 F-PAGE-003) | T-BLOG-001-INT-001 |
| 상태 | `date_published` 없는 글 | 200, 날짜 줄만 생략, 정렬 위치는 DB 의존 ⚠ | ❓ | T-BLOG-001-FUNC-002 |
| 경계 | 소개가 15단어 이하 / 16단어 | 15단어에서 말줄임("…") | ❓ | T-BLOG-001-FUNC-003 |
| 상태 | 저자 2명 | "A, B" 쉼표로 이어서 표시 | 📖 | T-BLOG-001-FUNC-004 |

⚠ `-date_published`는 날짜 없는 글의 정렬 위치가 DB마다 다르다(SQLite와 PostgreSQL의 NULL 정렬 차이). 날짜 없는 글을 만들 수 있는지는 `date_published`가 필수가 아니라는 점(`null=True`)으로 알 수 있다.

#### F-BLOG-002 목록의 태그 모음
- **목적** 공개 글에 쓰인 태그를 이름순으로 한 번씩 보여 주고 각각 태그 보관함으로 연결한다.
- **입력** `GET /blog/` · **기대 결과** 태그 8개: baking, dessert, fermentation, fire, grain, sandwich, soda, yeast. 링크는 `/blog/tags/<slug>` (끝 슬래시 없음). ✅
- **현재 테스트** 🧪 `test_post_shows_tags`(글 상세의 태그)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | 태그 8개, 이름순 | ✅ | T-BLOG-002-FUNC-001 |
| 상태 | 글에 쓰이지 않는 태그(pineapple 등 5개) | 목록에 안 나옴 | ✅ | T-BLOG-002-FUNC-002 |
| 상태 | 태그를 가진 글만 비공개 | 그 태그가 목록에서 사라짐 | 📖 | T-BLOG-002-INT-001 |
| 상태 | 태그 0개 | 태그 줄 자체가 없음 | 📖 | T-BLOG-002-FUNC-003 |
| 경계 | 같은 태그를 쓰는 글 여러 개 | 태그는 1번만 | 📖(`set`) | T-BLOG-002-FUNC-004 |

⚠ 목록의 태그 링크는 끝 슬래시가 없어 클릭할 때마다 301 이동이 한 번 더 일어난다 ✅. 동작에는 지장이 없어 그대로 둔다.

#### F-BLOG-003 태그 보관함
- **목적** 한 태그가 붙은 글만 모아 보여 준다.
- **입력** `GET /blog/tags/<slug>/` · **기대 결과** 태그가 있으면 200, 그 태그의 공개 글만. 없는 태그면 `/blog/`로 302 + 안내 메시지.
- **현재 테스트** 🧪 `test_tag_archive_filters_posts`, `test_unknown_or_empty_tag_redirects_to_index`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/blog/tags/baking/` | 200, "Viewing all blog posts by baking", 글 1개(Sliced Bread) | ✅🧪 | T-BLOG-003-FUNC-001 |
| 정상 | `/blog/tags/fire/` | 글 1개(Bread and Circuses) | ✅ | T-BLOG-003-FUNC-002 |
| 상태 | 존재하지만 글 없는 태그 `/blog/tags/pie/`, `/pineapple/` | 200, 글 목록이 비어 있음 | ✅ | T-BLOG-003-FUNC-003 |
| 비정상 | 없는 태그 `/blog/tags/no_such/` | 302 → `/blog/`, 메시지 `There are no blog posts tagged with "no_such"` | ✅🧪 | T-BLOG-003-FUNC-004 |
| 비정상 | 대문자 `/blog/tags/Baking/` | 302 → `/blog/` (대소문자 구분) ⚠ | ✅ | T-BLOG-003-FUNC-005 |
| 누락 | `/blog/tags/` (태그 없음) | 302 → `/blog/`, 메시지 **없음** | ✅🧪 | T-BLOG-003-FUNC-006 |
| 비정상 | `/blog/tags/a%20b/`, `%E2%9C%93`(✓) | 404 (경로 규칙 `[\w-]+` 밖) | ✅ | T-BLOG-003-FUNC-007 |
| 경계 | 끝 슬래시 없음 `/blog/tags/baking` | 301 → 슬래시 있는 주소 | ✅ | T-BLOG-003-FUNC-008 |
| 상태 | 태그의 글이 모두 비공개 | 200, 빈 목록 | 📖 | T-BLOG-003-INT-001 |
| 상태 | 태그 보관함 페이지 형태 | 이동 경로·활성 메뉴·`<title>`의 페이지명 없음 ⚠ | ✅ | T-BLOG-003-REG-001 |

선정 근거: 라우트 정규식(`^tags/$`, `^tags/([\w-]+)/$`)과 `Tag.DoesNotExist` 분기가 만드는 분기 전부(정상·없음·누락·잘못된 문자). 판을 올리다 실제로 깨진 곳(modelcluster 6에서 태그 필터가 500)이라 REG 성격 케이스를 둔다.

⚠ 대소문자: slug는 소문자인데 URL이 대문자면 "태그 없음"으로 처리한다. 방문자가 대문자로 입력할 일은 드물어서 위험은 작지만 의도 확인은 못했다.

#### F-BLOG-004 글 상세
- **목적** 글의 영웅 이미지·제목·부제, 소개, 저자, 게시일, 태그, 본문을 보여 준다.
- **입력** `GET /blog/wild-yeast/` · **기대 결과** 200, 제목 "Tracking Wild Yeast", 부제 "The art of cultivating yeast", 저자 "Roberta Johnson", 게시일 "Jan. 12, 2019", 태그 링크, 본문. ✅(화면 비교)
- **현재 테스트** 🧪 `test_post_shows_tags`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/blog/wild-yeast/` | 위 요소 모두 | ✅🧪 | T-BLOG-004-FUNC-001 |
| 상태 | 태그 없음 | 태그 영역 없음 | 📖 | T-BLOG-004-FUNC-002 |
| 상태 | 저자 없음 | 저자 영역 없음(편집 화면은 저자 최소 1명을 요구) | 📖 | T-BLOG-004-FUNC-003 |
| 상태 | `date_published` 없음 | 날짜 줄 없음 | 📖 | T-BLOG-004-FUNC-004 |
| 비정상 | `/blog/nope/` | 404 | ✅ | T-BLOG-004-FUNC-005 |
| 상태 | 글에 태그 2개 | 각 태그가 `/blog/tags/<slug>`(끝 슬래시 없음)로 연결 | ✅ | T-BLOG-004-FUNC-006 |

---

### 4.6 LOCATION — 위치

기반 데이터: 위치 6개. ⚠ **예제 데이터의 slug와 제목이 다르다**: Hof=`/locations/new-york/`, Vik=`/locations/london/`, Selfoss=`/locations/wellington/` ✅ (Reykjavik·Höfn·Akranes는 일치). 테스트는 제목이 아니라 URL로 접근한다. 영업시간 7행(월~일)씩.

#### F-LOCATION-001 위치 목록
- **목적** 공개 위치를 제목 가나다(알파벳)순으로 이미지·주소·지도 링크와 함께 보여 준다.
- **입력** `GET /locations/` · **기대 결과** 6개, 순서: Akranes, Hof, Höfn, Reykjavik, Selfoss, Vik. ✅
- **현재 테스트** 🧪 `test_every_location_renders`(렌더만, 순서 없음)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | 6개, 위 순서 | ✅ | T-LOCATION-001-FUNC-001 |
| 경계 | 비ASCII 제목("Höfn") | Hof 다음, Reykjavik 앞 (DB 정렬 규칙에 따름) ⚠ | ✅(SQLite) / ❓(PostgreSQL) | T-LOCATION-001-FUNC-002 |
| 상태 | 위치 1개 비공개 | 5개 | 📖 | T-LOCATION-001-INT-001 |
| 상태 | 지도 링크 | `https://google.com/maps/?q=<lat_long>` | 📖 | T-LOCATION-001-FUNC-003 |

⚠ 정렬에 쓰는 `order_by('title')`은 DB의 정렬 규칙에 의존한다. SQLite(바이트 순)와 PostgreSQL(로캘 순)에서 "Höfn"의 위치가 달라질 수 있다. 운영 DB와의 일치는 실행해 확인하지 못했다.

#### F-LOCATION-002 위치 상세(주소·본문·지도 좌표)
- **목적** 이름, 소개, 본문, 주소와 지도를 보여 준다.
- **입력** `GET /locations/reykjavik/` · **기대 결과** 200, 주소, 지도 좌표 `lat=64.144018`, `long=" -21.950953"`(앞에 공백) ✅ → 지도 스크립트는 Google Maps API 키로 로드.
- **현재 테스트** 🧪 `test_location_detail_context_and_hours`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/locations/reykjavik/` | 200, 주소 표시, `lat`·`long` 컨텍스트 | ✅🧪 | T-LOCATION-002-FUNC-001 |
| 경계 | 쉼표 뒤 공백 있는 좌표 `64.144018, -21.950953` | `long`에 앞 공백이 남지만 지도 스크립트에는 영향 없음 ⚠ | ✅ | T-LOCATION-002-FUNC-002 |
| 경계 | 좌표 형식 `63.9095213,-16.7093877`(공백 없음) | 정상 | ✅ | T-LOCATION-002-FUNC-003 |
| 비정상 | 좌표 `abc` 저장 시도(관리자) | 형식 오류 `Lat Long must be a comma-separated numeric lat and long` | 📖(`RegexValidator`) | T-LOCATION-002-FUNC-004 |
| 비정상 | 좌표 `-91,200`(범위 밖) | 형식은 통과(정규식은 숫자만 검사) ⚠ | 📖 | T-LOCATION-002-FUNC-005 |
| 상태 | 좌표 문자열에 쉼표 없음(DB에 직접 저장된 경우) | 화면이 500(`split(",")[1]` IndexError) ⚠ | 📖 | T-LOCATION-002-REG-001 |
| 비정상 | `/locations/nope/` | 404 | ✅ | T-LOCATION-002-FUNC-006 |
| 상태 | 외부 지도 스크립트 | 키 있는 URL이 페이지에 포함 | 📖 | T-LOCATION-002-FUNC-007 |

⚠ `GOOGLE_MAP_API_KEY`가 `settings/base.py`에 **소스에 직접** 적혀 있다(실제 키처럼 보이는 값). 비밀 값이 저장소에 있는 것이 의도인지 확인하지 못했다. 화면 검증 때 지도는 키 제한으로 플레이스홀더만 보였다.

#### F-LOCATION-003 영업시간 표시
- **목적** 요일별 영업시간을 보여 준다. 휴무면 "Closed" 표기, 시각이 없으면 비운다.
- **입력** `GET /locations/new-york/`(Hof) · **기대 결과** 월 08:00~18:00, 화·수 08:00~20:00, 목·금 08:00~17:00, 토·일 휴무. ✅
- **현재 테스트** 🧪 `test_location_detail_context_and_hours`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 위 Hof | 7줄, 평일 시각, 주말 휴무 | ✅🧪 | T-LOCATION-003-FUNC-001 |
| 상태 | 영업시간 0행 | 영업시간 표 영역 없음, 상단 문구는 "currently closed" | 📖 | T-LOCATION-003-FUNC-002 |
| 상태 | 열림 시각만 있고 닫힘 시각 없음 | `08:00 -` 처럼 열림 시각만 표시, 오류 없음 | 📖(`{% if hours.closing_time %}`) | T-LOCATION-003-FUNC-003 |
| 상태 | `closed=True` | 시각 대신 `Closed` 표시(시각 값이 남아 있어도 무시) | 📖 | T-LOCATION-003-FUNC-004 |
| 정상 | 요일 선택값(`MON·TUES·WED·THUR·FRI·SAT·SUN`) | 모두 표시 | ✅ | T-LOCATION-003-FUNC-005 |

#### F-LOCATION-004 "지금 영업 중" 표시
- **목적** 위치 상세 상단에 현재 영업 여부를 문구로 보여 준다: 영업 중이면 `This location is currently open`, 아니면 `Sorry, this location is currently closed`. 영업시간 행이 하나도 없는 위치도 "closed" 문구가 나온다.
- **입력** 서버의 현재 시각(UTC; `TIME_ZONE='UTC'`) · **기대 결과** 월 08:00 ≤ 시각 ≤ 18:00이면 열림. 양 끝 시각 **포함** ✅.
- **데이터 제약** 현재 시각에 의존하므로 시각 고정(L4)이 필수. 이 기능의 테스트는 시각을 고정하지 않으면 요일·시각마다 결과가 달라진다.
- **현재 테스트** 없음(시각 의존 때문에 단언을 만들지 않았다)

| 구분 | 입력(요일·시각, Hof 월 08:00~18:00) | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 직전 | 월 07:59:59 | `currently closed` | 📖 | T-LOCATION-004-FUNC-001 |
| 경계 | 월 08:00:00 | `currently open` | ✅ | T-LOCATION-004-FUNC-002 |
| 정상 | 월 12:00 | `currently open` | ✅ | T-LOCATION-004-FUNC-003 |
| 경계 | 월 18:00:00 | `currently open`(닫는 시각 포함) | ✅ | T-LOCATION-004-FUNC-004 |
| 직후 | 월 18:00:01 | `currently closed` | 📖 | T-LOCATION-004-FUNC-005 |
| 상태 | 일 12:00 (`closed=True`, 시각 null) | `currently closed` | ✅ | T-LOCATION-004-FUNC-006 |
| 비정상 | 월요일 행이 **2개**(편집자가 실수로 추가) | 위치 상세가 **500** ⚠ | ✅ | T-LOCATION-004-REG-001 |
| 상태 | `closed=True`인데 시각 값이 남아 있고 시각이 그 안 | `currently open`으로 나옴(`closed`를 보지 않음) ⚠ | ✅ | T-LOCATION-004-REG-002 |

⚠ **기존 버그로 의심되는 동작 두 가지**(모두 실행 확인, 원본 코드와 같은 로직이므로 업그레이드로 생긴 것이 아니다):
1. 같은 요일 영업시간 행이 둘 이상이면 `MultipleObjectsReturned`가 처리되지 않아 위치 상세가 500이다.
2. `closed` 체크는 표시에서만 쓰이고 `is_open`에서는 무시된다.
현대화 단계에서는 **고치지 않고** 테스트로 현재 동작을 고정(REG)하거나 사람이 결정할 때까지 보류한다.

---

### 4.7 GALLERY — 갤러리

#### F-GALLERY-001 갤러리 이미지 목록
- **목적** 편집자가 고른 컬렉션의 이미지를 격자로 보여 준다.
- **입력** `GET /gallery/` · **기대 결과** 200, 컬렉션 "Bakeries"의 이미지 11장. ✅(예제)
- **현재 테스트** 🧪 `test_gallery_shows_images_of_its_collection`
- **연계** 컬렉션 이름 변경·이미지 이동은 관리자(F-ADMIN-007)에서 하고 결과가 여기에 나타난다.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 예제 그대로 | Bakeries 컬렉션 11장만(다른 컬렉션 이미지 없음) | 🧪 | T-GALLERY-001-FUNC-001 |
| 상태 | `collection=None` | 200, 이미지 0장 | ✅ | T-GALLERY-001-FUNC-002 |
| 상태 | 빈 컬렉션 | 200, 이미지 0장 | ✅ | T-GALLERY-001-FUNC-003 |
| 경계 | 이미지 1장 | 1장 | ❓ | T-GALLERY-001-FUNC-004 |
| 상태 | 하위 컬렉션의 이미지 | 선택한 컬렉션 **직속**만 나옴(하위 제외) | 📖(`filter(collection=…)`) | T-GALLERY-001-FUNC-005 |
| 상태 | 컬렉션 선택지 | `Root`는 선택 불가(`limit_choices_to`) | 📖 | T-GALLERY-001-FUNC-006 |

---

### 4.8 SEARCH — 사이트 검색

코드: `search/views.py`(함수 뷰), 템플릿 `search/search_results.html`. 개발 환경은 DB 검색 백엔드, 운영(Elasticsearch 설정 시)은 다른 분기를 탄다. 📖

공통 사실 ✅: 검색 대상은 BlogPage·BreadPage·LocationPage의 `title`과 `body`(위치는 `address`도). 대소문자 구분 없음, 앞뒤 공백 무시. 결과 제목은 `Blog post:`·`Location:`·`Bread`(콜론 없음) 머리말과 함께 링크로 나온다.

#### F-SEARCH-001 검색 결과
- **목적** 검색어와 맞는 빵·글·위치를 보여 준다.
- **입력** `GET /search/?q=<검색어>` · **기대 결과** 200, "You searched for “<검색어>”"와 결과 목록.
- **현재 테스트** 🧪 `test_search_finds_content_and_echoes_query`, `test_search_is_limited_to_content_types`

| 구분 | 입력 `q` | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `bread` | 5건: Black bread, Bread and Circuses, The Great Icelandic Baking Show, The Joy of (Baking) Soda, The Greatest Thing Since Sliced Bread | ✅ | T-SEARCH-001-FUNC-001 |
| 정상 | `bagel` | 1건: Bagel(빵) | ✅ | T-SEARCH-001-FUNC-002 |
| 정상 | `Reykjavik` | 1건: 위치 Reykjavik | ✅ | T-SEARCH-001-FUNC-003 |
| 정상 | `Iceland` | 7건(위치 6 + 글 1), 위치는 `Location:` 머리말 | ✅ | T-SEARCH-001-FUNC-004 |
| 경계 | `BREAD`, `  bread `(공백) | `bread`와 같은 결과 | ✅ | T-SEARCH-001-FUNC-005 |
| 경계 | `a`(한 글자) | 200, 결과 5건(느슨하게 맞음) | ✅ | T-SEARCH-001-FUNC-006 |
| 경계 | 300자 문자열 | 200, 0건, 오류 없음 | ✅ | T-SEARCH-001-FUNC-007 |
| 비정상 | `%`, `"bread"`(따옴표), `<script>` | 200, 0건, 오류 없음 | ✅ | T-SEARCH-001-FUNC-008 |
| 경계 | `?q=bread&q=x`(같은 키 두 번) | 마지막 값 `x`를 사용 → 200, `No results found` | ✅ | T-SEARCH-001-FUNC-009 |
| 상태 | 검색 대상이 아닌 페이지(About, Gallery, Contact Us)의 본문 단어 | 결과에 안 나옴(개발 환경) | 🧪 | T-SEARCH-001-FUNC-010 |
| 상태 | 빵 비공개 후 `bagel` | 0건 | ✅ | T-SEARCH-001-INT-001 |
| 상태 | 새 빵을 공개 추가 후 그 이름 검색 | 1건 (색인이 갱신됨) | ❓ | T-SEARCH-001-INT-002 |
| 상태 | 쿼리 문자열이 결과 화면에 그대로 | HTML 이스케이프됨(`<` → `&lt;`) | 📖(결과가 있을 때만 에코) | T-SEARCH-001-SEC-001 |

⚠ **원본과 다른 결과 하나**: `bread`를 검색하면 원본(2.16)은 빵 Bagel도 냈다. 원인은 원본 검색이 콘텐츠 유형을 구분하지 않아 이미지 "Rye Bread"가 같은 번호(pk 39)의 Bagel 페이지로 잘못 연결된 것이다. 현행은 나오지 않는다. 이 케이스(`bread`)의 기대값은 현행 값(5건)이다. `UPGRADE.md`에 기록됨.

⚠ **환경에 따라 달라지는 동작**: 운영에서 Elasticsearch를 쓰면 `Page.objects.live().search()` 한 줄로 **모든 페이지 유형**(홈·표준·갤러리 포함)을 검색하고, 템플릿은 블로그·위치가 아니면 전부 `Bread`로 표기한다. 개발 환경 테스트는 이 분기를 지나지 않는다(F-OPS-003).

⚠ `search_description`을 `|safe`로 출력한다(`{{ result.specific.search_description|safe }}`). 편집자가 입력하는 값이라 입력자가 신뢰되는 환경에서는 문제가 없지만, 편집자 계정이 탈취되면 저장형 XSS 통로가 된다. 예제 데이터에는 이 필드에 값이 없어 실행 확인은 못했다 ❓.

#### F-SEARCH-002 검색 결과 페이지 나누기(10건씩)
- **입력** `GET /search/?q=…&page=N` · **기대 결과** 항상 200, 잘못된 번호는 가까운 쪽으로.
- **현재 테스트** 🧪 `test_search_pagination_edge_cases`(200 여부)

| 구분 | 입력(결과 건수, 쿼리) | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 직전 | 9건, `page=1` | 9건, 번호 없음 | 📖 | T-SEARCH-002-FUNC-001 |
| 경계 | 10건, `page=1` | 10건 | 📖 | T-SEARCH-002-FUNC-002 |
| 직후 | 11건, `page=1` | 10건 + 다음 쪽 | 📖 | T-SEARCH-002-FUNC-003 |
| 정상 | 11건, `page=2` | 1건 | 📖 | T-SEARCH-002-FUNC-004 |
| 비정상 | 5건(`bread`)에서 `page=2`, `0`, `-1`, `abc`, `999` | 모두 200, 마지막 쪽(=1쪽) | ✅ | T-SEARCH-002-FUNC-005 |
| 누락 | `page=`(빈 값) | 200, 1쪽 | ❓ | T-SEARCH-002-FUNC-006 |

예제 데이터는 검색 결과가 최대 7건이라 11건 상황을 만들려면 Factory로 빵·글을 추가해야 한다. 검색 색인(`update_index`)이 갱신되는 방식으로 만들어야 한다(Factory가 `save_revision().publish()`를 쓰면 신호로 색인이 갱신되는지 구현 단계에서 확인).

#### F-SEARCH-003 검색어 없음 · 결과 없음 안내
- **입력** `GET /search/`, `?q=`, `?q=zzzzqq` · **기대 결과** 200.
  - 검색어가 없거나 빈 값: `You didn’t search for anything!`
  - 검색어는 있으나 결과 없음: `No results found`
- **현재 테스트** 🧪 `test_search_without_query_or_hits`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 누락 | `/search/` | 200, 안내 문구, 기록 없음 | ✅🧪 | T-SEARCH-003-FUNC-001 |
| 누락 | `/search/?q=` | 위와 같음 | ❓ | T-SEARCH-003-FUNC-002 |
| 정상 | `/search/?q=zzzzqq` | 200, `No results found` | ✅ | T-SEARCH-003-FUNC-003 |

#### F-SEARCH-004 검색어 기록
- **목적** 검색한 말과 횟수를 기록해 편집자가 인기 검색어를 볼 수 있게 한다(관리자 "Promoted search results").
- **입력** 비어 있지 않은 `q` · **기대 결과** 해당 검색어의 `Query` 한 줄이 생기거나 기존 줄의 오늘 횟수가 1 늘어난다. 검색어는 소문자·공백 정리 후 저장. 빈 검색은 기록하지 않는다.
- **연계** F-ADMIN-008에서 목록으로 확인.
- **현재 테스트** 🧪 `test_search_records_query_hit`
- **이전 판 보존** 6.0에서 Query 모델이 옮겨졌고, 기존 검색 기록 7건이 판을 올린 뒤에도 남는다 ✅(`UPGRADE.md`).

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `?q=bread` 1회 | `Query("bread")` 1건, 오늘 횟수 +1 | 🧪 | T-SEARCH-004-FUNC-001 |
| 경계 | `?q=Bread`, `?q=  bread ` | 같은 검색어(`bread`)의 횟수가 계속 +1 | 📖 | T-SEARCH-004-FUNC-002 |
| 누락 | `/search/`, `?q=` | 기록 없음 | 📖 | T-SEARCH-004-FUNC-003 |
| 상태 | 결과 0건 검색 | 그래도 기록(결과 유무와 무관) | 📖(`Query.get` 호출이 결과 확인 뒤가 아님) | T-SEARCH-004-FUNC-004 |

---

### 4.9 FORM — 문의 폼 (`/contact-us/`)

기반 데이터: `FormPage` 1개, 필드 5개: `subject`(한 줄, 필수), `your_name`(한 줄, 필수), `your_email`(이메일, 필수), `purpose`(드롭다운 `Comment`·`Question`·`Feedback`, 필수), `body`(여러 줄, 필수). 받는 주소 `us@example.com`, 보내는 주소 `you@example.com`, 메일 제목 "Contact message from Wagtail Demo site". ✅

#### F-FORM-001 폼 표시
- **입력** `GET /contact-us/` · **기대 결과** 200, 5개 입력, 필수 표시(`*`), `purpose`는 선택지 3개.
- **현재 테스트** 🧪 `test_form_renders_all_fields`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `GET /contact-us/` | 필드 5개, 선택지 `Comment`·`Question`·`Feedback` | ✅🧪 | T-FORM-001-FUNC-001 |
| 상태 | 쿼리스트링 `?x=1` | 200, 무시 | ✅ | T-FORM-001-FUNC-002 |

#### F-FORM-002 문의 제출 성공
- **목적** 문의를 저장하고, 담당자에게 메일을 보내고, 방문자에게 감사 화면을 보여 준다.
- **입력** `POST /contact-us/` 유효한 값 5개 · **기대 결과** 200(리다이렉트 아님), 감사 문구(`thank_you_text`), `FormSubmission` 1건 저장, 메일 1통(제목은 **폼 설정의 고정 제목**이며 방문자가 쓴 `subject` 값이 아니다).
- **현재 테스트** 🧪 `test_valid_submission_stores_and_shows_thanks`
- **연계** 관리자 "Forms" 화면에서 접수 내역 조회 ❓(실행 안 함).

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `{subject:"Hi", your_name:"Ann", your_email:"ann@example.com", purpose:"Comment", body:"hello"}` | 200 감사 화면, 저장 1건, 메일 1통(`you@example.com` → `us@example.com`) | ✅🧪 | T-FORM-002-FUNC-001 |
| 경계 | `subject`가 255자 | 성공(저장·메일) | ✅ | T-FORM-002-FUNC-002 |
| 정상 | `purpose`의 세 선택지 각각 | 성공 | ❓(Comment만 확인) | T-FORM-002-FUNC-003 |
| 정상 | 이름에 한글("김철수") | 성공 | ✅ | T-FORM-002-FUNC-004 |
| 정상 | 본문에 HTML(`<b>x</b>`) | 성공, 메일은 텍스트로 그대로 | ✅ | T-FORM-002-FUNC-005 |
| 상태 | 같은 내용 2번 제출 | 2건 저장, 2통 발송(중복 방지 없음) | ✅ | T-FORM-002-FUNC-006 |
| 상태 | 성공 응답을 새로고침 | 같은 POST가 다시 제출됨(리다이렉트 없음) ⚠ | 📖(성공이 200 응답이라 브라우저 재전송 대상) | T-FORM-002-REG-001 |

⚠ 제출 성공 후 **PRG(리다이렉트 후 GET) 없이 200으로 감사 화면**을 낸다. 새로고침하면 같은 문의가 한 번 더 접수된다. Wagtail 기본 `FormPage.serve` 동작이며 이 프로젝트가 바꾸지 않았다.

#### F-FORM-003 문의 입력 검증
- **입력** 잘못된 값으로 `POST /contact-us/` · **기대 결과** 200, 폼이 오류와 함께 다시 나타남, 저장 0건, 메일 0통.
- **현재 테스트** 🧪 `test_invalid_submission_is_rejected_with_errors`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 누락 | `subject` 없음 | 거부, 저장 0·메일 0 | ✅ | T-FORM-003-FUNC-001 |
| 누락 | `your_name`, `your_email`, `purpose`, `body` 각각 없음(4건) | 모두 거부 | ✅ | T-FORM-003-FUNC-002 |
| 비정상 | `subject` 빈 문자열 | 거부 | ✅ | T-FORM-003-FUNC-003 |
| 비정상 | `your_email` = `nope` | 거부 | ✅ | T-FORM-003-FUNC-004 |
| 비정상 | `your_email` = `a@b`(점 없음) | 거부 | ✅ | T-FORM-003-FUNC-005 |
| 비정상 | `purpose` = `Hack`(목록에 없음) | 거부 | ✅ | T-FORM-003-FUNC-006 |
| 직후 | `subject` 256자 | 거부 | ✅ | T-FORM-003-FUNC-007 |
| 비정상 | `subject` 10만 자 | 거부(서버 오류 없음) | ✅ | T-FORM-003-FUNC-008 |
| 권한 | CSRF 토큰 없는 POST | 403 | 📖(테스트 클라이언트는 기본적으로 CSRF를 검사하지 않음) | T-FORM-003-SEC-001 |

선정 근거: 필드 5개 × 누락, 이메일 형식 2종, 선택지 밖 값, 글자 수 경계(255/256)가 이 폼의 검증이 만드는 전부다. 입력만 다르고 흐름은 같아 케이스 표 한 개로 합친다(`field`, `value`, `expect_errors`).

---

### 4.10 API — 읽기 전용 REST API (`/api/v2/`)

코드: `bakerydemo/api.py`가 `pages`·`images`·`documents` 세 엔드포인트만 등록한다. **`api_fields`를 어떤 모델에도 정의하지 않아** 응답은 `id`, `title`, `meta`만 담는다(본문·소개 같은 필드는 없다). ✅ 인증 없이 읽을 수 있다.

#### F-API-001 페이지 목록·상세
- **입력** `GET /api/v2/pages/` + 쿼리 · **기대 결과** `{meta:{total_count}, items:[…]}`. 항목은 `id`, `title`, `meta{type, detail_url, html_url, slug, first_published_at, locale}`. ✅
- **현재 테스트** 🧪 `test_pages_endpoint`, `test_type_filter_and_detail`, `test_limit_cap`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/api/v2/pages/` | 200, `total_count=30`, 항목 20개(기본 크기) | ✅🧪 | T-API-001-FUNC-001 |
| 정상 | `?type=breads.BreadPage` | 11건 | ✅🧪 | T-API-001-FUNC-002 |
| 정상 | `?slug=bagel` | 1건 | ✅ | T-API-001-FUNC-003 |
| 정상 | `?child_of=<빵 목록 id>` | 11건 | ✅ | T-API-001-FUNC-004 |
| 정상 | `?search=bread` | 5건 | ✅ | T-API-001-FUNC-005 |
| 정상 | `?type=blog.BlogPage&order=title&limit=2` | 2건, 제목순 | ✅ | T-API-001-FUNC-006 |
| 정상 | 상세 `/api/v2/pages/<Black bread의 id>/` | 200, `meta.type=breads.BreadPage` | ✅🧪 | T-API-001-FUNC-007 |
| 직전 | `?limit=19` | 19개 | 📖 | T-API-001-FUNC-008 |
| 경계 | `?limit=20` | 20개 | ✅ | T-API-001-FUNC-009 |
| 직후 | `?limit=21` | 400 `limit cannot be higher than 20` | ✅🧪 | T-API-001-FUNC-010 |
| 경계 | `?limit=0` | 200, 항목 0개(`total_count`는 그대로) | ✅ | T-API-001-FUNC-011 |
| 비정상 | `?limit=-1` | 400 `limit must be a positive integer` | ✅ | T-API-001-FUNC-012 |
| 비정상 | `?limit=abc` | 400 같은 메시지 | ✅ | T-API-001-FUNC-013 |
| 경계 | `?offset=999` | 200, 항목 0개 | ✅ | T-API-001-FUNC-014 |
| 비정상 | `?offset=-1`, `?offset=abc` | 400 `offset must be a positive integer` | ✅ | T-API-001-FUNC-015 |
| 비정상 | `?type=nope.Nope` | 400 `type doesn't exist` | ✅ | T-API-001-FUNC-016 |
| 비정상 | `?order=nope` | 400 `cannot order by 'nope' (unknown field)` | ✅ | T-API-001-FUNC-017 |
| 비정상 | `?foo=1` | 400 `query parameter is not an operation or a recognised field: foo` | ✅ | T-API-001-FUNC-018 |
| 비정상 | `?fields=introduction&type=breads.BreadPage` | 400 `unknown fields: introduction`(필드 미노출) | ✅ | T-API-001-FUNC-019 |
| 비정상 | `/api/v2/pages/9999/` | 404 | ✅ | T-API-001-FUNC-020 |
| 상태 | 비공개 페이지 | 목록·상세에서 제외 | ✅ | T-API-001-INT-001 |

⚠ `meta.html_url`·`detail_url`은 요청 주소가 아니라 **Site 레코드**(`127.0.0.1:8000`, 예제 데이터가 만든 사이트)를 기준으로 만들어진다. 예제 데이터를 그대로 두고 다른 호스트로 서비스하면 API와 **사이트맵**의 모든 절대 주소가 `http://127.0.0.1:8000/…`로 나온다 ✅. 운영에서는 관리자 "Sites"에서 호스트를 바꿔야 한다(F-OPS-001·003).

#### F-API-002 이미지·문서 엔드포인트
- **입력** `GET /api/v2/images/`, `/api/v2/documents/` · **기대 결과** 이미지 37건(항목 `id`, `title`, `meta{type, detail_url, download_url, tags}`), 문서 0건. ✅
- **현재 테스트** 🧪 `test_images_and_documents`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | `/api/v2/images/?limit=1` | `total_count=37`, 1건 | ✅🧪 | T-API-002-FUNC-001 |
| 정상 | 이미지 상세(`id=8`, "Roberta Johnson") | 200 | ✅ | T-API-002-FUNC-002 |
| 비정상 | 없는 이미지 `/api/v2/images/99999/` | 404 `No Image matches the given query.` | ✅ | T-API-002-FUNC-003 |
| 상태 | 문서 0건 | 200, `total_count=0` | ✅🧪 | T-API-002-FUNC-004 |
| 비정상 | 없는 문서 id | 404 | ✅ | T-API-002-FUNC-005 |
| 상태 | 새 이미지 업로드 | 이미지 목록 `total_count`가 1 증가 | ❓ | T-API-002-INT-001 |

#### F-API-003 API 경로 규칙
- **입력** `GET /api/v2/` 및 정의되지 않은 경로 · **기대 결과** `/api/v2/`(루트)는 404, `format=json`은 허용, 페이지 쓰기(POST 등)는 지원하지 않는다.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 비정상 | `GET /api/v2/` | 404 | ✅ | T-API-003-FUNC-001 |
| 정상 | `?format=json` | 200 | ✅ | T-API-003-FUNC-002 |
| 비정상 | `POST /api/v2/pages/` | 405 | ❓ | T-API-003-SEC-001 |
| 비정상 | `/api/v2/pages/find/?html_path=/breads/black-bread/` | 302 → `/api/v2/pages/<id>/` | ✅ | T-API-003-FUNC-003 |
| 비정상 | `?html_path=…`(`find/` 없이) | 400(인식되지 않는 파라미터) | ✅ | T-API-003-FUNC-004 |

---

### 4.11 ADMIN — 편집자 관리 화면 (`/admin/…`)

역할: 슈퍼유저 `admin`, 그룹 `Editors`(페이지 추가·수정, 게시 불가), `Moderators`(+게시·잠금). 예제 데이터에는 `admin`만 있고 두 그룹은 소속 사용자가 없다 ✅. Wagtail이 기본으로 주는 화면(사용자·그룹·워크플로우·보고서 등)은 프레임워크가 보증하므로 **이 프로젝트가 설정하거나 연결한 부분과, 방문자에게 영향을 주는 흐름**만 기능으로 본다.

#### F-ADMIN-001 로그인과 접근 차단
- **입력** 익명 요청 · **기대 결과** 로그인 화면은 누구나 열 수 있고, 그 밖의 `/admin/…`은 로그인으로 302(돌아올 주소 `next` 유지). Django 관리자 `/django-admin/`도 별도 로그인으로 302. 로그아웃은 POST만 허용(GET은 405). ✅
- **현재 테스트** 🧪 `test_login_page_is_public`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 익명 `GET /admin/login/` | 200 | ✅🧪 | T-ADMIN-001-FUNC-001 |
| 권한 | 익명 `GET /admin/`, `/admin/pages/3/edit/`, `/admin/snippets/`, `/admin/images/` | 302 → `/admin/login/?next=<요청 경로>` | ✅🧪 | T-ADMIN-001-SEC-001 |
| 권한 | 익명 `GET /django-admin/` | 302 → `/django-admin/login/?next=/django-admin/` | ✅ | T-ADMIN-001-SEC-002 |
| 정상 | 올바른 계정으로 로그인 | `/admin/` 도착 | ❓ | T-ADMIN-001-FUNC-002 |
| 비정상 | 틀린 비밀번호 | 200, 로그인 화면에 오류, 세션 없음 | ❓ | T-ADMIN-001-FUNC-003 |
| 비정상 | 존재하지 않는 계정 | 위와 같은 오류(계정 유무를 구분해 알려 주지 않음) | ❓ | T-ADMIN-001-SEC-003 |
| 누락 | 비밀번호 비움 | 필수 오류 | ❓ | T-ADMIN-001-FUNC-004 |
| 상태 | 로그아웃(POST) 후 `/admin/` | 로그인으로 302 | ❓ | T-ADMIN-001-FUNC-005 |
| 상태 | 비활성(`is_active=False`) 사용자 | 로그인 불가 | ❓ | T-ADMIN-001-SEC-004 |

⚠ `admin` 계정의 비밀번호가 예제 데이터에서 `changeme`다(문서화된 개발용 값). 운영에 예제 데이터를 그대로 올리면 이 계정이 열려 있다(F-OPS-001).

#### F-ADMIN-002 페이지 탐색과 편집 화면 열기
- **입력** `GET /admin/pages/`, `/admin/pages/<id>/edit/` · **기대 결과** 대시보드와 페이지 탐색기 200, **페이지 유형 10종 모두** 편집 화면이 열린다(HomePage, StandardPage, BreadsIndexPage, BreadPage, BlogIndexPage, BlogPage, LocationsIndexPage, LocationPage, GalleryPage, FormPage).
- **현재 테스트** 🧪 `test_dashboard_and_page_explorer`, `test_edit_form_opens_for_every_page_type`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 슈퍼유저 `GET /admin/`, `/admin/pages/` | 200 | ✅🧪 | T-ADMIN-002-FUNC-001 |
| 정상 | 유형별 대표 페이지 편집 화면(10종) | 모두 200 | ✅🧪 | T-ADMIN-002-FUNC-002 |
| 비정상 | 없는 페이지 `/admin/pages/99999/edit/` | 404 | ❓ | T-ADMIN-002-FUNC-003 |
| 상태 | 페이지 하위 추가 허용 유형 | BreadsIndexPage 아래는 BreadPage만, BlogPage 아래는 하위 없음, GalleryPage 아래는 하위 없음 | 📖(`subpage_types`·`parent_page_types`) | T-ADMIN-002-FUNC-004 |
| 비정상 | BreadPage를 BlogIndexPage 아래에 추가 시도 | 허용되지 않음(추가 화면이 열리지 않음) | ❓ | T-ADMIN-002-SEC-001 |

#### F-ADMIN-003 역할별 권한
- **입력** 사용자 역할별 요청 · **기대 결과** ✅(복사 DB에서 사용자 3종을 만들어 실행)

| 화면 | `Editors` | `Moderators` | 그룹 없음 |
|---|---|---|---|
| `/admin/`, `/admin/pages/` | 200 | 200 | 302(로그인) |
| 페이지 편집 화면 | 200 | 200 | 302 |
| 편집 화면의 **게시** 버튼 | 없음 | 있음 | — |
| 편집 화면의 **검토 요청** 버튼 | 있음 | 있음 | — |
| 편집 화면의 **삭제** 링크 | 없음 | 있음 | — |
| 이미지 `/admin/images/` | 200 | 200 | 302 |
| 스니펫 `/admin/snippets/` | 302(접근 거부) | 302 | 302 |
| 사용자 `/admin/users/` | 302 | 302 | 302 |

- **현재 테스트** 없음(사용자가 `admin` 하나뿐이라 역할별 테스트가 만들어지지 않음)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 권한 | Editors로 빵 편집 화면 | 200, 게시 버튼 없음, 검토 요청 있음 | ✅ | T-ADMIN-003-SEC-001 |
| 권한 | Moderators로 같은 화면 | 200, 게시·삭제 있음 | ✅ | T-ADMIN-003-SEC-002 |
| 권한 | 그룹 없는 사용자 | 로그인 화면으로 302 | ✅ | T-ADMIN-003-SEC-003 |
| 권한 | Editors가 `/admin/snippets/` | 302 | ✅ | T-ADMIN-003-SEC-004 |
| 권한 | Editors가 게시 요청(`action-publish`)을 직접 POST | 거부되고 비공개 유지 | ❓ | T-ADMIN-003-SEC-005 |
| 권한 | Editors가 `/admin/users/` | 302 | ✅ | T-ADMIN-003-SEC-006 |

⚠ 예제 데이터의 두 그룹은 **스니펫(국가·빵 종류·재료·사람·푸터) 권한이 없다**. 그래서 슈퍼유저가 아니면 "Bread Categories"·"Bakery Misc" 메뉴로 관리하는 참조 데이터를 편집할 수 없다(설계 의도인지 확인 못함).

#### F-ADMIN-004 편집 → 게시 → 공개 화면 반영 (핵심 연계 흐름)
- **목적** 편집자가 페이지를 고치고 게시하면 방문자 화면 전체(상세·목록·검색·API)에 반영되고, 초안으로 저장만 하면 반영되지 않는다.
- **입력** 슈퍼유저가 빵 "Black bread"의 제목·소개를 수정해 게시(`action-publish`) / 초안 저장.
- **기대 결과** ✅ 이 흐름 전체를 복사 DB에서 실행해 확인

| 단계 | 게시 후 | 초안 저장 후 |
|---|---|---|
| 관리자 POST | 302 → 페이지 탐색기 | 302 |
| 익명이 상세를 열면 | 새 제목·소개 | **이전 게시본** 그대로 |
| 빵 목록 | 새 제목 | 이전 제목 |
| 검색(`edited`) | 새 제목으로 검색됨 | — |
| API(`slug=black-bread`) | `title`이 새 제목 | — |
| 관리자 편집 화면 | 새 값 | 초안 값 |

- **현재 테스트** 없음(편집 화면 열기만 있다) → **현재 테스트가 보장하지 못하는 가장 큰 기능 흐름**이다.
- **데이터 구축 메모** 폼 제출 값은 `wagtail.test.utils.form_data`(`nested_form_data`, `streamfield`, `inline_formset`)로 만들면 스트림필드·인라인 패널 형식을 직접 쓰지 않아도 된다 ✅.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 제목·소개 수정 + 게시 | 위 표의 "게시 후" | ✅ | T-ADMIN-004-INT-001 |
| 상태 | 같은 수정을 초안 저장만 | 공개 화면 불변, 편집 화면은 초안 | ✅ | T-ADMIN-004-INT-002 |
| 비정상 | 제목을 빈 값으로 게시 | 200, 필수 오류, 게시 안 됨 | ❓ | T-ADMIN-004-FUNC-001 |
| 비정상 | 같은 부모 아래 중복 slug | 오류 | ❓ | T-ADMIN-004-FUNC-002 |
| 상태 | 게시 취소(unpublish) | 공개 화면에서 사라짐(F-PAGE-003) | ✅(코드 호출) / ❓(관리자 화면 조작) | T-ADMIN-004-INT-003 |
| 비정상 | 위치에 잘못된 좌표(`abc`) 저장 | 필드 오류, 게시 안 됨 | 📖(F-LOCATION-002) | T-ADMIN-004-FUNC-003 |
| 상태 | 새 빵 추가 → 게시 | 목록·검색·사이트맵·API에 나타남 | ❓ | T-ADMIN-004-INT-004 |
| 상태 | 문의 폼 제출 후 "Forms" 화면 | 접수 건이 목록에 나타남 | ❓ | T-ADMIN-004-INT-005 |

#### F-ADMIN-005 사용자 정의 메뉴와 목록 화면
- **목적** 프로젝트가 추가한 두 메뉴 묶음("Bread Categories"=재료·종류·국가, "Bakery Misc"=사람·푸터 문구)과 그 목록 화면. (Wagtail 6.0에서 `wagtail.contrib.modeladmin`이 별도 패키지 `wagtail-modeladmin`으로 바뀌었어도 주소·메뉴는 그대로여야 한다.)
- **입력** 슈퍼유저 `GET /admin/`, 목록 화면 · **기대 결과** 메뉴 두 개가 보이고 다음 다섯 목록이 200: `/admin/breads/breadingredient/`, `/admin/breads/breadtype/`, `/admin/breads/country/`, `/admin/base/people/`, `/admin/base/footertext/`.
- **현재 테스트** 🧪 `test_custom_menus_present`, `test_registered_list_screens`

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 대시보드 | `Bread Categories`, `Bakery Misc` 문구 | ✅🧪 | T-ADMIN-005-FUNC-001 |
| 정상 | 목록 5개 | 모두 200 | ✅🧪 | T-ADMIN-005-FUNC-002 |
| 정상 | 사람 목록의 검색(`first_name`·`last_name`·`job_title`)과 `job_title` 필터 | 조건에 맞는 행만 | ❓ | T-ADMIN-005-FUNC-003 |
| 정상 | 사람 목록의 썸네일 열 | 이미지 있는 사람은 50×50 썸네일, 없으면 빈 칸 | ❓ | T-ADMIN-005-FUNC-004 |
| 권한 | 일반 편집자가 `/admin/breads/country/` | 접근 거부 | ❓ | T-ADMIN-005-SEC-001 |

#### F-ADMIN-006 스니펫 · 참조 데이터 관리와 공개 화면 반영
- **목적** 국가·빵 종류·재료·사람·푸터 문구를 추가·수정·삭제하고, 그 영향이 공개 화면에 나타난다.
- **연계**: 국가 삭제 → 빵 상세에서 원산지 줄이 사라짐(`SET_NULL`, F-BREAD-003) · 푸터 문구 수정 → 모든 페이지의 푸터(F-NAV-004) · 사람 삭제 → 그 사람이 저자인 글에서 저자 표시 변화(F-BLOG-001).
- **현재 테스트** 🧪 목록 화면 열기만(F-ADMIN-005). 추가·수정·삭제는 없다.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 푸터 문구를 "Hello"로 수정 | 모든 공개 페이지 바닥에 "Hello" | ❓ | T-ADMIN-006-INT-001 |
| 상태 | 국가 하나 삭제 | 그 국가를 쓰던 빵의 원산지가 빈 값, 상세 200 | ❓ | T-ADMIN-006-INT-002 |
| 상태 | 사람 삭제(블로그 저자 연결 있음) | 연결된 글의 저자 연결도 삭제(`CASCADE`), 글은 남음 | 📖 | T-ADMIN-006-INT-003 |
| 정상 | 새 재료 추가 후 빵에 연결 | 빵 상세에 재료 표시 | ❓ | T-ADMIN-006-INT-004 |
| 비정상 | 재료 이름을 빈 값으로 저장 | 필수 오류 | ❓ | T-ADMIN-006-FUNC-001 |

#### F-ADMIN-007 이미지 · 문서 · 컬렉션 관리
- **목적** 이미지·문서를 올리고 컬렉션으로 나눈다. 컬렉션은 갤러리(F-GALLERY-001)와 그룹 권한에 쓰인다.
- **입력** `GET /admin/images/`, `/admin/documents/`, `/admin/collections/` · **기대 결과** 200. 이미지 37장, 문서 0건.
- **현재 테스트** 🧪 `test_images_and_search_promotions_screens`(이름과 달리 **검색 프로모션 화면은 포함하지 않는다** ⚠ 이름-내용 불일치)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 이미지·문서 목록, 업로드 폼(`/admin/images/add/`, `/admin/documents/add/`) | 200 | ✅ | T-ADMIN-007-FUNC-001 |
| 정상 | 이미지 1×1 PNG 업로드 | 목록에 나타나고 API 이미지 수 +1 | ❓ | T-ADMIN-007-INT-001 |
| 비정상 | 이미지가 아닌 파일 업로드 | 거부 | ❓ | T-ADMIN-007-FUNC-002 |
| 상태 | 컬렉션 이동 → 갤러리 | 이미지가 다른 갤러리에 나타남 | ❓ | T-ADMIN-007-INT-002 |
| 권한 | Editors 이미지 목록 | 200 | ✅ | T-ADMIN-007-SEC-001 |

#### F-ADMIN-008 검색 프로모션 · 리다이렉트 · 사이트 · 폼 접수 화면
- **목적** 인기 검색어(`Query`) 확인과 추천 결과, 옛 주소 리다이렉트, 사이트 호스트 관리, 문의 접수 목록.
- **입력** 슈퍼유저 `GET /admin/searchpicks/`, `/admin/redirects/`, `/admin/sites/`, `/admin/forms/` · **기대 결과** 모두 200 ✅.
- **현재 테스트** 🧪 `/admin/redirects/`, `/admin/sites/`, `/admin/forms/`, `/admin/snippets/`가 200인지만. `searchpicks`는 없음 ⚠.

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 4개 화면 | 200 | ✅ | T-ADMIN-008-FUNC-001 |
| 정상 | 리다이렉트 `/old-bread` → `/breads/black-bread/`(영구) | 방문자가 `/old-bread` 요청 시 301 | ✅ | T-ADMIN-008-INT-001 |
| 정상 | 리다이렉트 `/old-page` → About 페이지(임시) | 302 → `/about/` | ✅ | T-ADMIN-008-INT-002 |
| 경계 | `/old-bread/`(끝 슬래시), `/old-bread?x=1` | 같은 301 | ✅ | T-ADMIN-008-INT-003 |
| 비정상 | `/OLD-bread`(대문자) | 리다이렉트와 일치하지 않음(대소문자 구분) → 슬래시 보정 301만 일어남 | ✅(301까지) / ❓(그 뒤 최종 응답) | T-ADMIN-008-INT-004 |
| 정상 | 검색 후 `/admin/searchpicks/` | 방금 검색한 말이 목록에 | ❓ | T-ADMIN-008-INT-005 |

---

### 4.12 OPS — 운영

#### F-OPS-001 예제 데이터 적재 명령 `load_initial_data`
- **목적** 새 환경에서 예제 사이트(페이지·이미지·사용자)를 한 번에 만든다. 미디어 파일을 설정된 저장소로 복사하고, 기본 사이트(`localhost`)와 "Welcome to your new Wagtail site!" 페이지를 지운 뒤 픽스처를 적재하고 검색 색인을 만든다.
- **입력** `manage.py load_initial_data` · **기대 결과** 마지막에 `Awesome. Your data is loaded! …` 출력, 라이브 페이지 30개, `admin`/`changeme`, Site = `127.0.0.1:8000`. ✅(Docker 검증 때 실행)
- **현재 테스트** 🧪 `SiteTestCase`가 같은 단계를 직접 호출해서 쓴다(명령 자체의 단언은 없음).

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 빈 DB(마이그레이션 직후)에서 실행 | 페이지 30, 이미지 37, 사용자 `admin` | ✅ | T-OPS-001-FUNC-001 |
| 상태 | 같은 명령을 **두 번** 실행 | 오류 없음, 페이지 수 그대로(픽스처가 pk를 지정), 미디어는 파일 이름이 겹치면 접미사가 붙은 복사본이 쌓일 수 있음 | ❓(두 번 실행해 보지 않음) | T-OPS-001-FUNC-002 |
| 상태 | 기본 사이트가 이미 있는 DB | 기본 사이트 삭제 후 적재 | 📖 | T-OPS-001-FUNC-003 |
| 비정상 | 마이그레이션 전 DB | 테이블 없음 오류 | ❓ | T-OPS-001-FUNC-004 |
| 상태 | 적재 직후 `GET /` , `sitemap.xml` | 200, 절대 주소는 `http://127.0.0.1:8000/…`(Site 기준) ⚠ | ✅ | T-OPS-001-FUNC-005 |

⚠ 적재 후 Site 호스트가 `127.0.0.1:8000`이고 `admin`의 비밀번호가 `changeme`다. 운영에서 예제 데이터를 쓸 때는 둘 다 바꿔야 한다. 문서(`readme.md`)에서 강조하는지는 확인하지 못했다.

#### F-OPS-002 정적 파일과 미디어 제공
- **목적** CSS·JS·글꼴·업로드 이미지를 방문자에게 준다. 개발은 Django가, 운영은 whitenoise(정적)와 uWSGI(`/media/`)가 준다.
- **입력** `GET /static/css/main.css`, `/static/fontawesome/fonts/…`, `/media/images/<파일>` · **기대 결과** 200, 올바른 콘텐츠 유형.
- **데이터** 업그레이드로 정적 파일이 바뀌었다(Bootstrap 5.3.9 번들, Font Awesome 4.7 자체 포함, jQuery 제거) → 옛 파일 경로 참조가 없어야 한다(404 없음).

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 개발 서버 `/static/css/main.css`, `/static/css/bootstrap.min.css`, `/static/js/bootstrap.bundle.min.js` | 200 | ✅(화면 비교 중 로드 확인) | T-OPS-002-FUNC-001 |
| 정상 | 운영 이미지(Docker) `/static/css/main.css`, `/media/images/Bagel.width-500.jpg` | 200 | ✅(Docker 검증) | T-OPS-002-FUNC-002 |
| 비정상 | 삭제된 `static/js/jquery-1.12.4.min.js` 참조 | 어느 템플릿도 참조하지 않음 | ✅(`grep`) | T-OPS-002-REG-001 |
| 상태 | 아이콘 글꼴 `/static/fontawesome/fonts/fontawesome-webfont.woff2` | 200 | ❓ | T-OPS-002-FUNC-003 |

#### F-OPS-003 운영 설정(환경변수)
- **목적** 같은 코드가 환경변수로 운영 설정을 바꾼다: `DJANGO_SECRET_KEY`(없으면 임시 키 생성 후 경고), `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`(`;` 구분, 기본 `*`), `DJANGO_SECURE_SSL_REDIRECT`, `DATABASE_URL`, `CACHE_URL`, `AWS_*`/`GS_*`(저장소), `ELASTICSEARCH_*`(검색).
- **입력** 환경변수 조합 · **기대 결과**(Docker 이미지에서 실행) ✅

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | compose(PostgreSQL 17 + Redis) | 주요 URL 9종 200 | ✅ | T-OPS-003-INT-001 |
| 정상 | `AWS_STORAGE_BUCKET_NAME` + 키 | 기본 저장소가 S3 | ✅ | T-OPS-003-FUNC-001 |
| 정상 | `GS_BUCKET_NAME` + `GS_PROJECT_ID` | 기본 저장소가 Google Cloud Storage | ✅ | T-OPS-003-FUNC-002 |
| 정상 | `ELASTICSEARCH_ENDPOINT` + `ELASTICSEARCH_USE_SSL=on` | 검색 백엔드가 Elasticsearch 9, 주소 `https://…:9200` | ✅(접속은 안 함) | T-OPS-003-FUNC-003 |
| 상태 | 환경변수 없음 | 파일 저장소(FileSystemStorage), DB 검색 백엔드 | ✅ | T-OPS-003-FUNC-004 |
| 상태 | `DJANGO_SECRET_KEY` 없음 | 경고 출력, 임시 키로 기동 | ✅ | T-OPS-003-FUNC-005 |
| 상태 | `DJANGO_ALLOWED_HOSTS` 미설정 | 모든 호스트 허용(`*`) ⚠ | 📖 | T-OPS-003-SEC-001 |
| 비정상 | `DJANGO_ALLOWED_HOSTS=a.com;b.com`에서 `Host: c.com` | 400 | ❓ | T-OPS-003-SEC-002 |
| 상태 | 운영의 이메일 설정 | `MAILERS`가 **콘솔 백엔드**, `WAGTAILADMIN_BASE_URL`이 `http://localhost:8000` ⚠ | 📖 | T-OPS-003-FUNC-006 |
| 상태 | Elasticsearch 사용 시 검색 결과 | 모든 페이지 유형을 검색(F-SEARCH-001 ⚠) | ❓(실제 ES 없음) | T-OPS-003-INT-002 |

⚠ 운영 설정의 이메일은 콘솔 출력이라 문의 메일이 **실제로 발송되지 않고**, 알림 메일의 링크가 `localhost`를 가리킨다(원본부터 같은 값을 이름만 바꿔 옮김). 운영에 쓰려면 환경변수로 받도록 바꿔야 한다. ⚠ 이전 판의 AWS 서명 요청(`aws-requests-auth`)은 새 Elasticsearch 클라이언트에서 지원되지 않아 옮기지 않았다.

#### F-OPS-004 기존 DB의 판 올림 보존
- **목적** 2022년 DB(`bakerydemodb`)를 코드와 함께 올려도 모든 콘텐츠가 그대로다. 판을 건너뛰지 않고 판마다 `migrate`한다(`CLAUDE.md`).
- **입력** 원본 DB의 사본에 `migrate` · **기대 결과** ✅(업그레이드 중 실행·확인)
  - 페이지 본문(StreamField) 27페이지·37블록이 저장 형태까지 동일
  - 검색 기록 7건 유지(예제 데이터 3건 + 기준선 확인 중 쌓인 4건)(6.0에서 이전 모델로 복사)
  - 그룹 권한 7건이 새 형식(`permission`)으로 변환
  - `makemigrations --check`가 "No changes detected"
- **현재 테스트** 없음(1회성 실행으로 확인, 자동화되지 않음)

| 구분 | 입력 | 기대 결과 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 원본 DB 사본 → 최신 판 migrate | 오류 없음 | ✅ | T-OPS-004-INT-001 |
| 정상 | 본문 비교(`dump_bodies`) | 27페이지·37블록 동일 | ✅ | T-OPS-004-REG-001 |
| 정상 | 검색 기록 | 7건 유지(예제 3건 + 기준선 확인 중 쌓인 4건) | ✅ | T-OPS-004-REG-002 |
| 비정상 | **5.2를 거치지 않고 6.0으로** migrate | 검색 기록이 사라짐 | ✅ | T-OPS-004-REG-003 |
| 정상 | 갱신된 DB로 서버 기동 후 주요 URL 12종 | 모두 200, `/nonexistent/`만 404 | ✅ | T-OPS-004-INT-002 |

### 4.13 기존 테스트에 발급한 ID — 위 케이스 표에 맞는 행이 없던 6건

기존 테스트 38개에 ID를 붙이는 과정에서, 위 표의 예약 ID로 설명되지 않는 테스트 6개에 같은 기능 아래 번호를 이어서 발급했다. 나머지 32개는 위 표의 `🧪` 행 ID를 그대로 썼다. 전체 대응은 `docs/traceability/registry.json`.

| 구분 | 테스트가 하는 일 | 대상 기능 | 근거 | 케이스 |
|---|---|---|---|---|
| 정상 | 공개된 모든 페이지가 200으로 열린다(예제 데이터 30개) | PAGE-001 외 11개 | ✅🧪 | T-PAGE-001-FUNC-004 |
| 정상 | 주요 URL 7종이 기대한 페이지 유형으로 응답한다 | NAV-001 외 6개 | ✅🧪 | T-NAV-001-FUNC-008 |
| 비정상 | 빵 목록의 `?page=` 비정상 값에도 200 | BREAD-002 | ✅🧪 | T-BREAD-002-FUNC-008 |
| 정상 | 모든 위치 페이지가 200으로 열린다 | LOCATION-001, 002 | ✅🧪 | T-LOCATION-001-FUNC-004 |
| 비정상 | 검색 결과의 `?page=` 비정상 값에도 200 | SEARCH-002 | ✅🧪 | T-SEARCH-002-FUNC-007 |
| 정상 | 이미지·문서·리다이렉트·사이트·폼·스니펫 관리 화면이 200 | ADMIN-007, 008 | ✅🧪 | T-ADMIN-007-FUNC-003 |

---

## 5. 기능 간 연계와 데이터 정합성

여러 화면·기능에 걸쳐 같은 데이터가 쓰이는 곳이다. 근거 표시는 §0.1과 같다. 각 줄은 추후 `INT` 유형 테스트와 매핑의 "다대다" 항목이 된다.

| # | 연계 | 흐름(원인 → 결과) | 관련 기능 | 근거 |
|---|---|---|---|---|
| L1 | 게시 상태 | 페이지 비공개 → 상세 404, 목록·검색·사이트맵·API·메뉴·홈 추천에서 모두 빠짐 | PAGE-003 ↔ NAV-001·008, BREAD-001, BLOG-001·002, LOCATION-001, SEARCH-001, API-001, HOME-004 | ✅(빵 기준 5곳) · 📖(나머지) |
| L2 | 편집 → 공개 | 관리자에서 수정·게시 → 상세·목록·검색·API 즉시 반영, 초안 저장은 반영 안 됨 | ADMIN-004 ↔ BREAD-001·003, SEARCH-001, API-001 | ✅ |
| L3 | 검색 → 기록 → 관리자 | 방문자 검색 → `Query` 증가 → "Promoted search results"에 노출 | SEARCH-004 ↔ ADMIN-008 | 🧪(기록) · ❓(관리자 화면) |
| L4 | 문의 → 접수·메일 | 폼 제출 → `FormSubmission` 저장 + 메일 1통 → 관리자 Forms 목록 | FORM-002 ↔ ADMIN-004·008, OPS-003(메일 백엔드) | 🧪 · ❓(Forms 목록) |
| L5 | 참조 데이터 → 공개 화면 | 푸터 문구·국가·재료·사람 수정/삭제 → 푸터, 빵 상세, 블로그 저자 변화 | ADMIN-006 ↔ NAV-004, BREAD-003, BLOG-001·004 | 📖 · ❓ |
| L6 | 컬렉션 → 갤러리 | 이미지 컬렉션 이동 → 해당 갤러리에 나타남/사라짐 | ADMIN-007 ↔ GALLERY-001, API-002 | 📖 · ❓ |
| L7 | Site 레코드 → 절대 주소 | Site 호스트(`127.0.0.1:8000`)가 사이트맵·API의 모든 절대 주소를 결정 | OPS-001 ↔ NAV-008, API-001 | ✅ |
| L8 | 메뉴 표시 설정 → 메뉴 | 페이지의 "메뉴에 표시" → 상단 메뉴·하위 메뉴(드롭다운) | ADMIN-004 ↔ NAV-001·002 | ✅🧪 |
| L9 | 태그 → 목록 → 보관함 | 글의 태그 → 목록의 태그 모음 → 태그 보관함 → 없는 태그면 메시지 + `/blog/` | BLOG-002 ↔ BLOG-003 ↔ NAV-006 | ✅ |
| L10 | 저자 → 글 표시 | 글에 연결된 사람 → 목록 카드와 상세의 저자 | ADMIN-006 ↔ BLOG-001·004 | 📖 |
| L11 | 리다이렉트 → 방문자 | 관리자의 리다이렉트 규칙 → 옛 주소 요청 시 301/302 | ADMIN-008 ↔ NAV-007 | ✅ |
| L12 | 데이터 이전 → 전체 | 판 올림 후 본문·검색 기록·권한 보존 | OPS-004 ↔ 모든 공개 기능 | ✅ |
| L13 | 색인 → 검색 | 페이지 게시/수정/비공개 → 검색 색인 갱신 → 검색 결과 | SEARCH-001 ↔ ADMIN-004, PAGE-003 | ✅(비공개·수정) · ❓(새 페이지 추가) |
| L14 | 운영 환경 → 검색·저장소 | 환경변수가 검색 백엔드·저장소를 바꿈 → 같은 코드가 다른 결과 | OPS-003 ↔ SEARCH-001, ADMIN-007 | ✅(설정 연결) · ❓(실서비스) |

## 6. 기존 버그로 의심되는 동작 모음 (고치지 않고 기록)

현대화 목표는 "기능 보존"이므로 **여기 있는 항목은 수정 대상이 아니다**. 고칠지는 사람이 정한다. "확인"열의 ✅는 실행으로 재현했다는 뜻이다.

| 번호 | 내용 | 영향 | 확인 | 관련 기능·케이스 |
|---|---|---|---|---|
| S-01 | 같은 요일의 영업시간 행이 2개 이상이면 위치 상세가 500 | 편집자 실수 한 번으로 해당 위치 페이지가 열리지 않음 | ✅ | LOCATION-004-REG-001 |
| S-02 | `is_open`이 `closed` 체크를 무시(휴무로 표시했는데 시각이 남아 있으면 영업 중) | 잘못된 영업 안내 | ✅ | LOCATION-004-REG-002 |
| S-03 | 좌표 형식은 숫자만 검사(위도 범위 등 무검사), 쉼표가 없으면 화면 500 | 관리자 검증을 우회해 저장된 값에서만 발생 | 📖 | LOCATION-002-FUNC-005, -REG-001 |
| S-04 | 블로그 태그 보관함은 페이지 컨텍스트 없이 렌더(이동 경로·활성 메뉴·`<title>`의 페이지명 없음) | 화면 일관성 | ✅ | NAV-003-REG-001, BLOG-003-REG-001 |
| S-05 | 목록의 태그 링크가 끝 슬래시 없이 만들어져 클릭마다 301 | 요청 1회 낭비 | ✅ | BLOG-002 |
| S-06 | 태그 주소가 대소문자를 구분(`/Baking/` → 없는 태그로 처리) | 사용자가 대문자 주소를 입력하면 안내 메시지 | ✅ | BLOG-003-FUNC-005 |
| S-07 | 검색 결과에서 `search_description`을 `\|safe`로 출력 | 편집자 입력이 필터 없이 출력(저장형 XSS 통로) | 📖(예제에 값 없음) | SEARCH-001 |
| S-08 | Elasticsearch 환경에서는 검색이 모든 페이지 유형을 대상으로 하고 머리말이 `Bread`로만 표기 | 환경별 결과 차이, 개발 테스트로 안 잡힘 | 📖 | SEARCH-001, OPS-003-INT-002 |
| S-09 | 문의 제출 성공이 200 화면(리다이렉트 없음) → 새로고침 시 재제출 | 문의 중복 접수 | 📖 | FORM-002-REG-001 |
| S-10 | Google Maps API 키가 `settings/base.py`에 소스로 포함 | 비밀 값 노출 가능성 | 📖 | LOCATION-002 |
| S-11 | 예제 데이터의 위치 slug와 제목이 어긋남(Hof=`new-york`, Vik=`london`, Selfoss=`wellington`) | 테스트·문서에서 혼동 | ✅ | LOCATION 전반 |
| S-12 | 적재한 Site 호스트가 `127.0.0.1:8000`로 고정 → 사이트맵·API 절대 주소가 호스트와 무관하게 이 값 | 운영 SEO·API 링크 오류 | ✅ | API-001, NAV-008, OPS-001 |
| S-13 | 운영 설정의 이메일이 콘솔 백엔드, `WAGTAILADMIN_BASE_URL`이 `localhost:8000` | 운영 메일 미발송·링크 오류 | 📖 | OPS-003-FUNC-006, FORM-002 |
| S-14 | 운영 `ALLOWED_HOSTS` 기본값이 `*` | 호스트 헤더 공격 방어 약화 | 📖 | OPS-003-SEC-001 |
| S-15 | `date_published` 없는 글의 정렬 위치가 DB마다 다름 | 목록 순서 불안정 | 📖 | BLOG-001-FUNC-002 |
| S-16 | 위치 정렬(`order_by('title')`)이 DB 로캘에 의존(비ASCII 이름) | SQLite와 PostgreSQL에서 순서 차이 가능 | ❓ | LOCATION-001-FUNC-002 |
| S-17 | 예제 그룹 `Editors`·`Moderators`가 스니펫 권한이 없음 | 일반 편집자는 참조 데이터 관리 불가 | ✅ | ADMIN-003, ADMIN-006 |
| S-18 | 테스트 `test_images_and_search_promotions_screens`가 이름과 달리 검색 프로모션 화면(`/admin/searchpicks/`)을 열지 않음 | 테스트 이름과 내용 불일치(기능 공백) | ✅ | ADMIN-008 |
| S-19 | 예제 `admin`의 비밀번호가 `changeme` | 운영에 예제 데이터를 쓰면 계정 노출 | ✅ | ADMIN-001, OPS-001 |
| S-20 | `People.thumb_image`가 모든 예외를 삼키는 `except:` | 이미지 오류가 조용히 가려짐 | 📖 | ADMIN-005-FUNC-004 |
| S-21 | API가 `api_fields`를 정의하지 않아 본문·소개를 노출하지 않음 | 데모 용도에는 충분하나 API 기능이 빈약 | ✅ | API-001-FUNC-019 |
| S-22 | 빵 목록 정렬 `first_published_at`은 편집자가 바꿀 수 없어 수정·재게시해도 순서 불변 | 의도일 가능성이 높음 | 📖 | BREAD-001 |

## 7. 아직 확인하지 못한 것 (❓의 원인별 정리)

| 원인 | 해당 | 해소 방법(추후) |
|---|---|---|
| 예제 데이터로는 상황을 만들 수 없음 | BREAD-002 경계(12·13개), SEARCH-002 경계(10·11건), HOME-004 한도(4·3·6), GALLERY 이미지 1장, BLOG 날짜 없음 | Factory로 데이터 생성 |
| 외부 서비스 필요 | PAGE-002 임베드(oEmbed), LOCATION-002 지도 실제 로드, OPS-003 실제 S3·GCS·Elasticsearch·SMTP | 대체(mock)로 서버 쪽 연결만 확인하고 실서비스는 별도 환경 |
| 브라우저 필요 | NAV-002·009 클릭 동작 | 헤드리스 브라우저 점검 또는 수동 점검 항목으로 분리 |
| 사람 결정 필요 | §6의 ⚠ 전체 | 고칠지/현행 고정할지 결정 |
| 시간 의존 | LOCATION-004(현재 시각), PAGE-003 예약 게시 | 시각 고정 도우미 |
| 아직 실행하지 않음 | ADMIN-001 로그인 정상·실패·로그아웃, ADMIN-004 오류 경로, ADMIN-006·007 추가·수정·삭제, API-003 쓰기 거부, OPS-001 중복 실행 | 구현 단계에서 먼저 실행해 현재 동작을 확인 |
| 요청 하나로는 확인 못 함 | NAV-006 메시지 소멸, ADMIN-003 직접 POST 거부 | 세션이 유지되는 다중 요청 테스트 |

## 8. 현재 테스트 → 기능 대응

기존 테스트 38개는 ID와 대상 기능을 코드(`@test_id`, `@covers`)와 `docs/traceability/registry.json`에 기록했다. 아래 표는 레지스트리에서 생성한 것이다(수정은 레지스트리에서). 점검은 `python3 tools/harness.py validate`.

| 테스트 ID | 테스트(파일 · 클래스 · 함수) | 검증하는 기능 |
|---|---|---|
| T-ADMIN-001-FUNC-001 | `test_api_and_admin.py` · `AdminTests` · `test_login_page_is_public` | ADMIN-001 |
| T-ADMIN-002-FUNC-001 | `test_api_and_admin.py` · `AdminTests` · `test_dashboard_and_page_explorer` | ADMIN-002 |
| T-ADMIN-002-FUNC-002 | `test_api_and_admin.py` · `AdminTests` · `test_edit_form_opens_for_every_page_type` | ADMIN-002 |
| T-ADMIN-005-FUNC-001 | `test_api_and_admin.py` · `AdminTests` · `test_custom_menus_present` | ADMIN-005 |
| T-ADMIN-005-FUNC-002 | `test_api_and_admin.py` · `AdminTests` · `test_registered_list_screens` | ADMIN-005 |
| T-ADMIN-007-FUNC-003 | `test_api_and_admin.py` · `AdminTests` · `test_images_and_search_promotions_screens` | ADMIN-007, ADMIN-008 |
| T-API-001-FUNC-001 | `test_api_and_admin.py` · `ApiTests` · `test_pages_endpoint` | API-001 |
| T-API-001-FUNC-002 | `test_api_and_admin.py` · `ApiTests` · `test_type_filter_and_detail` | API-001 |
| T-API-001-FUNC-010 | `test_api_and_admin.py` · `ApiTests` · `test_limit_cap` | API-001 |
| T-API-002-FUNC-001 | `test_api_and_admin.py` · `ApiTests` · `test_images_and_documents` | API-002 |
| T-BLOG-001-FUNC-001 | `test_public_site.py` · `BlogTests` · `test_posts_listed_newest_first` | BLOG-001 |
| T-BLOG-003-FUNC-001 | `test_public_site.py` · `BlogTests` · `test_tag_archive_filters_posts` | BLOG-003 |
| T-BLOG-003-FUNC-004 | `test_public_site.py` · `BlogTests` · `test_unknown_or_empty_tag_redirects_to_index` | BLOG-003, NAV-006 |
| T-BLOG-004-FUNC-001 | `test_public_site.py` · `BlogTests` · `test_post_shows_tags` | BLOG-004, BLOG-002 |
| T-BREAD-001-FUNC-001 | `test_public_site.py` · `BreadsTests` · `test_index_lists_all_breads_on_one_page` | BREAD-001 |
| T-BREAD-002-FUNC-008 | `test_public_site.py` · `BreadsTests` · `test_pagination_edge_cases_still_render` | BREAD-002 |
| T-BREAD-003-FUNC-001 | `test_public_site.py` · `BreadsTests` · `test_bread_detail_shows_origin_type_and_ingredients` | BREAD-003 |
| T-FORM-001-FUNC-001 | `test_public_site.py` · `ContactFormTests` · `test_form_renders_all_fields` | FORM-001 |
| T-FORM-002-FUNC-001 | `test_public_site.py` · `ContactFormTests` · `test_valid_submission_stores_and_shows_thanks` | FORM-002 |
| T-FORM-003-FUNC-001 | `test_public_site.py` · `ContactFormTests` · `test_invalid_submission_is_rejected_with_errors` | FORM-003 |
| T-GALLERY-001-FUNC-001 | `test_public_site.py` · `GalleryTests` · `test_gallery_shows_images_of_its_collection` | GALLERY-001 |
| T-HOME-001-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_home_page` | HOME-001 |
| T-LOCATION-001-FUNC-004 | `test_public_site.py` · `LocationTests` · `test_every_location_renders` | LOCATION-001, LOCATION-002 |
| T-LOCATION-002-FUNC-001 | `test_public_site.py` · `LocationTests` · `test_location_detail_context_and_hours` | LOCATION-002, LOCATION-003 |
| T-NAV-001-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_main_menu_links_to_top_sections` | NAV-001 |
| T-NAV-001-FUNC-008 | `test_public_site.py` · `PageServingTests` · `test_known_urls` | NAV-001, PAGE-001, BREAD-001, BLOG-001, LOCATION-001, GALLERY-001, FORM-001 |
| T-NAV-002-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_main_menu_shows_child_pages_in_a_dropdown` | NAV-002 |
| T-NAV-003-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_inner_page_has_breadcrumbs_and_footer` | NAV-003, NAV-004 |
| T-NAV-005-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_header_search_form` | NAV-005 |
| T-NAV-007-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_unknown_url_is_404` | NAV-007 |
| T-NAV-008-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_sitemap_lists_every_live_page` | NAV-008, PAGE-003 |
| T-OPS-001-FUNC-001 | `test_public_site.py` · `PageServingTests` · `test_site_has_expected_page_inventory` | OPS-001 |
| T-PAGE-001-FUNC-004 | `test_public_site.py` · `PageServingTests` · `test_every_live_page_renders` | HOME-001, HOME-003, PAGE-001, PAGE-002, BREAD-001, BREAD-003, BLOG-001, BLOG-004, LOCATION-001, LOCATION-002, GALLERY-001, FORM-001 |
| T-SEARCH-001-FUNC-001 | `test_public_site.py` · `SearchTests` · `test_search_finds_content_and_echoes_query` | SEARCH-001 |
| T-SEARCH-001-FUNC-010 | `test_public_site.py` · `SearchTests` · `test_search_is_limited_to_content_types` | SEARCH-001 |
| T-SEARCH-002-FUNC-007 | `test_public_site.py` · `SearchTests` · `test_search_pagination_edge_cases` | SEARCH-002 |
| T-SEARCH-003-FUNC-001 | `test_public_site.py` · `SearchTests` · `test_search_without_query_or_hits` | SEARCH-003 |
| T-SEARCH-004-FUNC-001 | `test_public_site.py` · `SearchTests` · `test_search_records_query_hit` | SEARCH-004 |

**현재 테스트가 하나도 닿지 않는 기능 11개**(추후 가장 먼저 테스트를 만들 후보): F-HOME-002, F-HOME-004, F-NAV-009, F-LOCATION-004, F-API-003, F-ADMIN-003, F-ADMIN-004, F-ADMIN-006, F-OPS-002, F-OPS-003, F-OPS-004.

## 9. 통계와 자체 검토

### 9.1 통계 (스크립트로 계산)

| 도메인 | 기능 | 케이스(예약) | ✅ 실행 확인 | 📖 코드 근거 | ❓ 미확인 | 🧪 기존 테스트가 이미 고정 | ⚠ 의심 동작 포함 |
|---|---|---|---|---|---|---|---|
| HOME | 4 | 16 | 5 | 6 | 4 | 2 | 0 |
| NAV | 9 | 38 | 29 | 7 | 2 | 7 | 1 |
| PAGE | 3 | 16 | 5 | 6 | 5 | 2 | 0 |
| BREAD | 3 | 20 | 8 | 9 | 2 | 4 | 0 |
| BLOG | 4 | 26 | 15 | 9 | 2 | 5 | 3 |
| LOCATION | 4 | 26 | 15 | 11 | 1 | 3 | 6 |
| GALLERY | 1 | 6 | 2 | 2 | 1 | 1 | 0 |
| SEARCH | 4 | 27 | 14 | 8 | 3 | 4 | 0 |
| FORM | 3 | 18 | 15 | 2 | 1 | 2 | 1 |
| API | 3 | 32 | 29 | 1 | 2 | 6 | 0 |
| ADMIN | 8 | 50 | 23 | 3 | 26 | 7 | 0 |
| OPS | 4 | 24 | 16 | 3 | 5 | 0 | 4 |
| **합계** | **50** | **299** | **176** | **67** | **54** | **43** | **15** |

- 케이스 유형: FUNC 226, INT 41, REG 10, SEC 22
- 근거 표시는 한 케이스에 여러 개가 겹칠 수 있어 합이 케이스 수와 같지 않다.
- **발급된(코드와 레지스트리에 있는) 테스트 ID는 기존 테스트 38개뿐**이고 나머지 케이스는 "예약"이다.

### 9.2 자체 검토 결과

| 점검 | 방법 | 결과 |
|---|---|---|
| 기능 ID 형식·유일성 | 정규식(`glossary.json`)과 중복 검사 | 위반 0, 중복 0 (50개) |
| 도메인 번호 연속성 | 도메인별 001부터 빠짐없이 | 빠짐 0 |
| 케이스 ID 형식·유일성·참조 | 정규식, 중복, 케이스가 가리키는 기능 존재 | 위반 0, 중복 0, 끊어진 참조 0 (299개) |
| 기능마다 케이스 1개 이상 | 계산 | 누락 0 |
| 본문에서 언급한 기능 ID | 정의되지 않은 참조 검사 | 0 |
| 기존 테스트 38개가 §8 표에 모두 있음 | 하네스 `validate`가 테스트 파일(AST)과 레지스트리를 대조 | 누락 0 |
| 누락된 기능 | 코드(URL·모델·뷰·템플릿 태그·훅·명령·설정)와 화면을 기능에 대응해 점검 | 아래 §9.3 |
| 중복 기능 | 같은 동작을 두 번 정의했는지 | 없음. 단 NAV-005(검색 폼)와 SEARCH-001은 입구와 결과로 분리 |
| 데이터 구축 가능성 | 각 기능이 요구하는 상태를 §3의 Factory·Fixture로 만들 수 있는지 | 가능. 어려운 곳: 임베드(외부 접속), 시각 고정, 브라우저 동작 → §7 |

### 9.3 범위에서 의도적으로 뺀 것

- **Wagtail 기본 기능**(사용자·그룹 관리 화면, 워크플로우, 보고서, 미리보기, 버전 기록, 다국어 `simple_translation`/`locales`, 임베드 관리)은 프레임워크 책임이라 기능으로 세지 않았다. 이 프로젝트가 켜 둔 앱이지만 설정·확장이 없다.
- **Django 관리자 `/django-admin/`**: 접근 차단만 ADMIN-001에 포함.
- **`/documents/`**: Wagtail 문서 제공 경로. 예제에 문서가 0건이라 동작을 볼 수 없다(ADMIN-007·API-002에서 업로드 후 확인하도록 남김).
- **개발 서버 전용 경로**(`/test404/`, `/test500/`, `/__debug__/`, `favicon.ico` 리다이렉트): `DEBUG`일 때만 있다.
- **사용하지 않는 코드**: 템플릿 `search/search_box.html`, `tags/table_of_contents_menu.html`, `tags/sidebar_menu.html`은 어디서도 쓰이지 않는다(참조 검색으로 확인). 기능이 아니다.
- **서버 내부 함수**: `BlogIndexPage.get_posts`, `BreadsIndexPage.paginate` 같은 것은 화면 동작(BLOG-003, BREAD-002)을 통해서만 본다.

### 9.4 다음 단계(매핑·하네스)가 이 문서에서 가져갈 것

1. **§4 카드의 `F-…` 제목** → 기능 레지스트리(ID, 이름, 도메인, 상태 `active`).
2. **§4 케이스 표의 `T-…`** → 테스트 레지스트리의 예약 ID.
3. **§8 표** → (완료) `docs/traceability/registry.json`으로 옮겨 졌다.
4. **§5 연계표** → `INT` 테스트와 기능 간 의존(영향 범위 계산)의 입력.
5. **§6·§7** → 사람의 결정이 필요한 항목과 구현 단계의 선행 실행 목록.
