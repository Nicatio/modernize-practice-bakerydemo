# bakerydemo 현대화 보고서 (2022 원본 → 2026)

브랜치 `upgrade/modernize`, 기준 태그 `legacy-start`.

| | 원본 | 현재 |
|---|---|---|
| Wagtail | 2.16.3 | 8.1 |
| Django | 4.0.10 | 6.1.4 |
| Python | 3.10.22 | 3.12.16 |
| 프런트 | jQuery 1.12.4 · Bootstrap 3.3 | Bootstrap 5.3.9 번들(jQuery 없음) |
| 테스트 | 0 | 37 (`bakerydemo/tests/`) |

재현: `requirements/lock-2026.txt` (새 가상환경에서 설치해 테스트 통과 확인).

## 방법
1. 2022 원본에서 사용자 기능을 고정하는 특성화 테스트 37개를 먼저 작성(공개 페이지·검색·태그·빵 목록·위치·갤러리·문의 폼·REST API·관리자). 원본에서 전부 통과.
2. Wagtail 공식 승급 안내(한 번에 한 기능 판씩)대로 2.16 → 3.0 → 4.0 → 4.1 → 4.2 → 5.0 → 5.1 → 5.2 → 6.0 → 6.1 → 6.2 → 6.3 → 6.4 → 7.0 → 7.1 → 7.2 → 7.3 → 7.4 → 8.0 → 8.1 → Django 6.1.
3. 판마다 `check`, `makemigrations --check`, 테스트 37개, 실제 작업 DB **사본**에 누적 `migrate`를 실행. 테스트 기대값은 한 번도 바꾸지 않았다(import 경로와 폐기된 설정 override만 조정).
4. 최종: deprecation 경고를 오류로 바꿔도 통과, 실서버(복사 DB)에서 URL 12종 응답 동일, StreamField 본문 27페이지·37블록이 원본과 동일.
5. 프런트는 같은 URL 11종을 헤드리스 Chrome으로 원본과 나란히 찍어 비교(1280px 전체, 600px 헤더·목록).

## 바뀐 것 (원인 → 조치)
| 판 | 변경 | 조치 |
|---|---|---|
| 3.0 | `BASE_URL` → `WAGTAILADMIN_BASE_URL` 권고, 필드 마이그레이션 | 설정 이름 변경, 마이그레이션 생성 |
| 4.0 | `wagtail.core`·`edit_handlers`·`*ChooserPanel`·`StreamFieldPanel` 폐기 | `wagtail`·`wagtail.admin.panels`·`FieldPanel`로 일괄 변경(과거 마이그레이션 import 포함) |
| 4.2 | StreamField JSON 필드 | `use_json_field=True` + 변환 마이그레이션 4개 (데이터 동일 확인) |
| 5.0 | Django 4.0 지원 중단, `wagtailfontawesome`이 `wagtail.core.hooks`를 import해 깨짐 | Django 4.2로, 패키지 제거(공개 사이트용 Font Awesome 4.7 CSS·글꼴을 static에 포함, 관리자 아이콘은 내장 SVG로) |
| 5.0 | `ClusterTaggableManager`에 Tag 직접 조회 불가 → `/blog/tags/<slug>/` 500 (테스트가 발견) | `tagged_items__tag=tag` 조회로 변경 |
| 6.0 | `wagtail.contrib.modeladmin` 제거 | 별도 패키지 `wagtail-modeladmin`(주소 그대로) |
| 6.0 | `Query` 모델 이동, 권한 모델 `permission_type` → `permission` | import 변경, 예제 데이터(픽스처) 모델명·필드 조정 |
| 7.3 | `Page.locale` 자동 채움 없음 | 픽스처 페이지 31개에 `locale: 1` |
| Django 5.0~6.1 | `USE_L10N`, `STATICFILES_STORAGE`/`DEFAULT_FILE_STORAGE`, `EMAIL_BACKEND` 폐기 | 제거 / `STORAGES` / `MAILERS` |
| 프런트 | Bootstrap 3 → 5 | 그리드·`data-bs-*`·`visually-hidden`·`img-fluid`·이동 경로·페이지네이션·드롭다운 마크업, `main.css`에 2022년 간격·제목 크기·햄버거 스타일 보강 |

## 동작이 원본과 다른 점
- **검색 "bread"**: 원본은 빵 페이지 Bagel을 결과에 냈는데, 이는 2.16 검색이 콘텐츠 타입을 구분하지 않아 이미지 "Rye Bread"(pk 39 = Bagel 페이지 pk)에 걸린 오탐이었다. 현행에서는 나오지 않는다(맞는 동작).
- **관리자 아이콘**: 메뉴·블록 아이콘이 Font Awesome 글꼴에서 Wagtail 내장 SVG로 바뀜(Wagtail 6.0이 아이콘 글꼴을 제거).
- **모바일 이동 경로**: 600px 이하에서 이동 경로 띠가 이제 보인다(원본은 숨겨졌음).

## 확인하지 못한 것
- **Docker·Heroku·Vagrant 배포 파일**(`Dockerfile` python:3.9, `.travis.yml`, `app.json`, `requirements/production.txt`의 옛 패키지)은 바꾸지 않았다. 이 환경에서 실행 검증이 불가능. `settings/production.py`는 문법과 `STORAGES` 구조만 확인.
- **하위 메뉴(드롭다운)**: 예제 데이터에 하위 메뉴가 없어 새 마크업을 실행해 보지 못했다. 햄버거 메뉴는 헤드리스 Chrome에서 열림·닫힘 확인.
- **Google 지도**: API 키가 없어 원본·현재 모두 플레이스홀더로만 확인.
- 판별 릴리스 노트를 전부 읽지는 않았다(3.0 · 4.1 · 4.2 · 5.1 · 5.2 · 6.1~6.4 · 7.1~7.4 · 8.1은 설치·테스트·`migrate` 결과로만 확인).
- 작업 DB `bakerydemodb`는 건드리지 않았다. **판을 건너뛰어 `migrate`하지 말 것**: 6.0의 검색 기록 복사 마이그레이션이 no-op이라 5.2를 거치지 않으면 검색 기록이 사라진다(사본으로 확인).

## 다음에 할 만한 것
- `Dockerfile`·CI를 Python 3.12 · 새 의존성으로 갱신하고 실제 컨테이너에서 확인.
- `base/templatetags`·`search/views.py`의 오래된 주석(문서 링크 3.2 · 4.0)과 사용하지 않는 템플릿(`search/search_box.html`, `tags/table_of_contents_menu.html`) 정리.
- 8.x에서 새로 추가된 opt-in 기능 검토.
