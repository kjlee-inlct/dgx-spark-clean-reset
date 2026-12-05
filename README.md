# DGX Spark Clean Reset (v0.9.6)
DGX OS, NVIDIA driver, CUDA, Docker Engine, SSH/Network 및 개발 소스를 유지하기 위한 audit-first 도구. Python 3.11+.
## 시작 (조회/계획)
```bash
mkdir -p reports
bash scripts/preflight.sh
python3 wizard.py
python3 wizard.py review reports/review-v095.json
bash tests/test_dry_run.sh
python3 -m unittest discover -s tests -v
```
실제 Docker 삭제는 명시적 custom/docker-only image 계획만 조건부 허용(설정/데이터 백업, 별도 daemon load 증거, 사용자 승인 필요). clean.sh/manager.py/reset_plan.py의 Docker apply는 차단. Full/keep-models/PLE-only apply 차단. 별도 file_reclaim 및 cache_purge CLI에서 제한적 실제 공간 회수 지원(실장비 미검증). 기존 PLE apply 경로는 차단. Cache/venv 격리와 user AI service 상태 변경은 별도 제한 CLI. 시스템 설정 자동 원복 없음.
## 현재 문서 (이전 버전 문서는 이력)
- [v0.9.5 사용법](docs/V096.md)
- [기능 상태](docs/FEATURE-MATRIX.md)
- [로드맵](docs/ROADMAP.md)
- [안전 계약](docs/SAFETY-CONTRACT.md)
- [시험 계획](docs/TEST-PLAN.md)
- [복구 절차](docs/RECOVERY-PROCEDURE.md)
- [실장비 수용](docs/DGX-ACCEPTANCE.md)
- [릴리스 체크리스트](docs/RELEASE-CHECKLIST.md)
- [인수인계](docs/SESSION-HANDOFF.md)

과거 사용법: V03–V08, V091–V094 in docs/. 최신 안전 계약 우선.
reports/, backups/, logs/, sessions/에는 비밀값이 포함될 수 있으므로 공유/커밋 금지. config.conf는 설명용; config.example.json은 Wizard 보호 설정.
실제 Docker/DGX 검증 NOT_RUN. 전체 초기화 BLOCKED. Production NOT_CERTIFIED.

## Field review continuation (Wizard-first)
- [Current candidate matrix](docs/WIZARD-CANDIDATE-MATRIX.md): all UX/FUNC items and source vs field acceptance.
- [Wizard evidence workflow](docs/WIZARD-EVIDENCE-20261202.md): use menus 10 → 09 → 11 → Docker/service review → 14/15 intent → 16–18 as relevant. Existing reports and backups are local and private. New automatic reports have local SHA256 sidecars.
- Menu 09 offers an explicitly confirmed privileged read-only child; inspect/trust the checkout before consenting. Root coverage is not global quiescence. Recovery/discard intent reports are not executable plans. Actual apply scope and safety contract are unchanged.
