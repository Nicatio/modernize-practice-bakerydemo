# 기능 – 코드 – 테스트 매핑과 변경분 선별 실행

한 파일이 기준이다: **`registry.json`**. 사람이 읽는 설명은 `docs/FEATURE_CHECKLIST.md`, 규칙은 `docs/TEST_STANDARDS.md`, ID 용어는 `glossary.json`. 도구는 표준 라이브러리만 쓰는 `tools/harness.py`.

## 1. 무엇이 어디에 있나

| 파일 | 내용 | 누가 고치나 |
|---|---|---|
| `registry.json` › `features` | 기능 ID → 이름, 상태(`active`/`retired`), 관련 **코드 목록** | 기능·코드를 바꾸는 사람(같은 커밋) |
| `registry.json` › `tests` | 테스트 ID → 상태, 검증하는 **기능 ID 목록**(다대다), 코드 위치(`locator`) | 테스트를 바꾸는 사람(같은 커밋) |
| `registry.json` › `rules` | 영향 판정 규칙: `ignore`(코드 동작과 무관), `global`(전체 회귀), `harness`(도구 자체) | 사람, 승인 후 |
| 테스트 코드 `@test_id`, `@covers` | 레지스트리와 같은 내용을 코드에서 한 번 더 선언 | 위와 같음 |

코드 항목은 `경로`, `경로::심볼`(클래스·함수·모듈 상수), 또는 `*` 패턴이다. 심볼을 쓰면 그 심볼을 건드린 변경만 해당 기능으로 이어진다.

## 2. 점검 (`validate`)

`python3 tools/harness.py validate [--strict]`

| 점검 | 결과 |
|---|---|
| ID 형식·사전에 없는 도메인/유형·JSON 중복 키 | 오류 |
| 테스트 ID 안의 `{DOMAIN}-{NNN}`이 가리키는 기능이 없음 | 오류 |
| 기능이 없는 테스트, 존재하지 않는 기능을 가리키는 테스트 | 오류 |
| 코드 경로·심볼·`locator`가 실제로 없음 | 오류 |
| 테스트 함수에 `@test_id`/`@covers`가 없음, 코드와 레지스트리의 ID·기능이 다름 | 오류 |
| 체크리스트(`FEATURE_CHECKLIST.md`)에 없는 기능·예약되지 않은 테스트 ID | 오류 |
| 지난 커밋에 있던 ID가 지워짐(재사용 방지; `retired`로 남겨야 함) | 오류 |
| 활성 기능인데 테스트가 하나도 없음 | 경고(`--strict`는 오류) |
| 어느 기능에도 속하지 않는 소스 파일 | 경고 |

## 3. 영향 분석과 선별 실행

```
python3 tools/harness.py impact [--base REF] [--files F...]   # 무엇이 영향받는지 보기만
python3 tools/harness.py run    [--base REF] [--files F...]   # 영향받는 테스트만 실행
python3 tools/harness.py run --full                            # 항상 전체
```

기본은 작업 트리 vs `HEAD`(추적 안 된 새 파일 포함). `--base`는 그 REF와의 차이.

판정 순서(파일마다):

1. `rules.ignore`(문서·저장소 메타 등) → 영향 없음.
2. `rules.harness`(`tools/*`, `docs/traceability/*`) → 하네스 자체 테스트.
3. `rules.global`(설정, URL, 마이그레이션, 픽스처, requirements, 테스트 기반 클래스) → **전체 회귀**.
4. `bakerydemo/tests/*.py` → 그 파일의 테스트.
5. 그 밖의 파일 → 변경된 **심볼**(diff 줄 범위 → 클래스/함수)을 찾고, 의존 그래프(파이썬 import, 템플릿 `extends`/`include`/`static`, 템플릿 태그 로드)를 따라 **그것에 기대는 노드를 모두** 모은 뒤, 레지스트리의 코드 목록과 겹치는 기능을 고른다. 그 기능을 검증하는 테스트가 선별 대상.
6. 어느 기능에도 이어지지 않는 파일 → **영향 범위를 확정할 수 없으므로 전체 회귀**.
   - 모듈 수준 변경(import, 상수)은 그 파일 전체로 본다.
   - 선별된 기능 중 테스트가 없는 기능이 있으면 경고를 출력한다(사람이 따로 확인).

레지스트리 점검에 오류가 있으면 `run`은 선별을 믿지 않고 전체를 실행한다.

## 4. 병합 전 게이트

`python3 tools/harness.py gate` — 레지스트리 점검 → `manage.py check` → `makemigrations --check --dry-run` → **전체 회귀(DeprecationWarning을 오류로)** → 하네스 자체 테스트. 하나라도 실패하면 종료 코드 1.

`python3 tools/harness.py install-hooks`로 `tools/hooks`를 git 훅 경로로 지정하면 `pre-push`, `pre-merge-commit`에서 자동 실행된다(로컬 설정이며 사람이 한 번 실행).

## 5. 변경할 때 지킬 것

| 하는 일 | 같은 커밋에서 고칠 곳 |
|---|---|
| 새 기능 | 체크리스트 카드 → `features`(코드 목록 포함) |
| 기능이 쓰는 코드/템플릿 이동·추가 | 그 기능의 `code` |
| 새 테스트 | 체크리스트의 예약 ID 사용(없으면 먼저 예약) → `tests` + `@test_id`·`@covers` |
| 테스트 이름·파일 이동 | `locator`만(ID는 그대로) |
| 기능·테스트 폐기 | `status: retired`(삭제 금지) |
| 새 소스 파일 | 기능의 `code`에 추가(안 하면 `validate` 경고, `run`은 전체 회귀) |

## 6. 한계 (알고 쓸 것)

- 의존 그래프는 정적 분석이다. 동적 import, 문자열로 만든 템플릿 이름, 설정으로 켜는 동작, 데이터(픽스처)로 생기는 동작은 따라가지 못한다. 그래서 설정·URL·픽스처·마이그레이션은 `global`로 두었다.
- 심볼 단위 선별의 정확도는 레지스트리의 `code` 목록이 얼마나 정확한지에 달렸다. 코드 목록이 부족하면 영향이 줄어 보인다. 전체 회귀가 최종 안전망이다.
- 기능 11개는 아직 테스트가 없다(`harness.py matrix`). 이 기능에만 영향이 있는 변경은 실행할 테스트가 없다는 경고가 나온다.
