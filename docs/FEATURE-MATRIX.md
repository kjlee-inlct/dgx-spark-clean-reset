# v0.9.6 현재 기능 및 수용 상태
| 대상 | 백업/복구 | 정리 | 실장비 |
|---|---|---|---|
| Image | archive + 별도 load 시험 | 조건부 Wizard | NOT_RUN |
| Container | inspect + rootfs export/import 시험 | BLOCKED | NOT_RUN |
| Volume | plain local archive + roundtrip + drift | BLOCKED | NOT_RUN |
| Network | 제한된 bridge capture/recreate 시험 | BLOCKED | NOT_RUN |
| Bind mount | 후보 조사, 제한된 host/model 백업 별도 | BLOCKED | NOT_RUN |
| Build cache | 사용량 조회 | BLOCKED | NOT_RUN |
| PLE/model | 단일 파일/모델 트리 백업, namespace 조사 | 단일 파일 조건부 격리/purge; 전체 트리 BLOCKED | NOT_RUN |
| Cache/venv | 격리 및 복구 | cache 조건부 purge; venv purge BLOCKED | NOT_RUN |
| User AI service | 상태 capture/restore | 제한된 독립 CLI | NOT_RUN |
| System service/kernel/mount | 조사/staging | BLOCKED | NOT_RUN |
| Full/keep-models/PLE-only | 검토 | BLOCKED | NOT_RUN |
CPU/CI 성공은 실장비 수용과 다르다. 최신 안전 계약 우선, 과거 버전 문서는 이력이다.

## Field review source update
Prior baseline menu review 01–18 executed: 7 PASS, 10 PARTIAL, 1 BLOCKED (operator handoff). This is not destructive acceptance. Current Wizard source changes and pending real-device evidence are in [WIZARD-CANDIDATE-MATRIX.md](WIZARD-CANDIDATE-MATRIX.md). New SHA real-device retest and auxiliary menus remain NOT_RUN. Intent review does not authorize deletion.
