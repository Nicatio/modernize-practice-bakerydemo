# 단계 검토 기록 (누적)

`docs/ROADMAP.md`의 단계마다 실행 · 검증 · 검토 기록(서식은 ROADMAP §4)을 **이 파일 하나에 이어서** 쓴다. 위에서 아래로 시간순이며, 이미 쓴 기록은 고치지 않고 정정은 새 항목으로 쓴다. 다음 단계는 직전 단계의 `REVIEW` 판정이 `승인`일 때만 시작한다(ROADMAP §1.2).

| 단계 | 상태 | 마지막 판정 | 날짜 |
|---|---|---|---|
| B-0 베이스라인 | 기록됨 | — | 2026-12-10 |
| S1 테스트 기반 정비 | 시작 전 | | |
| S2 빈 기능 채우기와 현재 동작 고정 | 시작 전 | | |
| S3 작업 DB 단계별 이주 리허설 | 시작 전 | | |
| S4 운영·보안 설정 정리 | 시작 전 | | |
| S5 프런트 검증과 최종 릴리스 | 시작 전 | | |

---

## B-0 베이스라인 — 2026-12-10

로드맵을 시작하기 전의 측정값이다. S1의 전후 비교는 이 표를 기준으로 한다.

- 커밋: `8f3d7ce` (main). 푸시된 곳은 `aa823e2`까지이며 이후 커밋은 로컬.
- 환경: Python 3.12.16 · Django 6.1.4 · Wagtail 8.1 (`.venv-312`).
- `python3 tools/harness.py gate`: registry 검증 PASS(오류 0, 경고 1) · `manage.py check` PASS · `makemigrations --check --dry-run` PASS · 전체 회귀 38/38 PASS(DeprecationWarning을 오류로) · 하네스 자체 테스트 25/25 PASS.
- 레지스트리: 기능 50 · 테스트 38 · 코드의 테스트 함수 38(불일치 0).
- 테스트가 없는 활성 기능 11개: F-ADMIN-003, F-ADMIN-004, F-ADMIN-006, F-API-003, F-HOME-002, F-HOME-004, F-LOCATION-004, F-NAV-009, F-OPS-002, F-OPS-003, F-OPS-004.
- 열린 결정: 의심 동작 S-01~S-22 전부 `결정 대기`.
- 작업 DB `bakerydemodb`: 2.16 시점 그대로(마이그레이션 185). 기준선 확인 때 쌓인 검색어 4건(`bread`, `wagtail`, `icelandic`, `zzzz`)과 2026-12-10자 조회수 4행은 사용자 승인으로 삭제했다(`FEATURE_CHECKLIST.md` §0.1.1). 삭제 후 검색어 3건 · 조회수 3행 · 페이지 31 · 마이그레이션 185 · `integrity_check` ok.

### 전후 비교용 테스트 결과 스냅샷 (S1 시작 시 채움)

```
(S1 시작 시 `manage.py test bakerydemo.tests -v 2`의 테스트별 결과를 여기에 붙인다)
```
