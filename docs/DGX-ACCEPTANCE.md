# DGX 실장비 수용 체크리스트
현재 NOT_RUN. 먼저 read-only inventory, audit, verify 및 정확한 OS/driver/Docker 버전을 기록한다.
1. 테스트 전 baseline, SSH/네트워크, GPU, CUDA, Dashboard 정상 여부 기록.
2. 운영 환경과 분리된 테스트 volume/image를 사용. 테스트 데이터 외 삭제 금지.
3. volume archive 및 trial 복원, 파일 해시/권한 비교.
4. 별도 테스트 daemon 또는 장비에서 image save/load 시험, 태그 충돌 확인.
5. PLE 파일의 device/inode, maps/smaps/fd 및 mount namespace 조사. 미관측은 미사용 증거가 아님.
6. 실패/중단 후 journal 검토. 불확실한 작업 자동 재실행 금지.
7. 재부팅은 운영자 승인 후 수동 수행, 전후 비교.
8. 결과별 PASS/FAIL/UNVERIFIED/NOT_RUN 기록. 실제 전체 초기화는 별도 승인 및 수용 후 진행.

## v0.9 명령
- bash scripts/preflight.sh (읽기 전용, 보고서 생성)
- bash scripts/postflight.sh reports/baseline-XXXX.json (동일 장비 전후 비교)
- python3 -m acceptance.image_trial BACKUP_DIR ENTRY_INDEX OUTPUT_JSON (dry-run)
- 위 명령 --apply는 별도 비어 있는 시험 daemon/장비에서만 운영자 승인 후 수행. 원본 daemon ID와 같으면 차단. 시험 image는 남겨 둔다.
- volume trial은 기존 backup.volume_archive 사용. 운영 데이터 삭제 금지.
보고서에는 경로/패키지/네트워크 등의 민감 정보가 포함될 수 있다. 공유 전 검토.

## v0.9.5 추가 수용 항목 (NOT_RUN)
별도 빈 disposable daemon에서 network_trial 및 rootfs_trial을 수행한다. network 설정 비교와 rootfs import ID 확인은 전체 container/network 복구 인증이 아니다. Bind mount 경로 및 데이터 백업 범위를 검토한다. Volume drift 결과만으로 삭제하지 않는다. 시험 자원 보존. TEST-PLAN.md 및 FEATURE-MATRIX.md 참조.

## v0.9.6 (NOT_RUN)
별도 시험 파일 및 다른 파일시스템 백업으로 quarantine/restore/purge 시험. 열린 mmap/FD 차단, 실제 disk delta 및 복원 hash 확인. 운영 PLE 삭제 금지 권고. Cache는 재생성 시험 필요.

## WP1-D read-only 재수용 준비 (NOT_RUN)
[WP1-FIELD-REACCEPTANCE.md](WP1-FIELD-REACCEPTANCE.md)의 Wizard 절차 및 판정 기준을 우선 적용한다. [WP1-INTEGRATION-ACCEPTANCE.md](WP1-INTEGRATION-ACCEPTANCE.md)의 CI 근거는 실장비 수용과 별개이다. 관리자 관측은 메뉴의 명시적 OBSERVE 동의만 허용하며, 기존 파괴적 시험 및 --apply는 별도 승인 대상이다. E-01~E-10 OPEN, NOT_CERTIFIED / BLOCKED / execution_plan false 유지.
