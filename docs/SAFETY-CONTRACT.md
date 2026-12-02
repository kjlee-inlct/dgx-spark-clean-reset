# 현재 안전 계약 (v0.9.6)
- Wizard 메뉴는 조회/계획 전용. 실제 Docker 삭제는 custom/docker-only의 명시적 image만 조건부 허용.
- Plan, daemon, 보호 정책, 의존성, 설정 백업, 이미지 archive 및 별도 daemon load 증거, 사용자 승인, 실행 직전 재검증 필수.
- Container/volume/network/build cache 및 전체 모델 트리 purge 차단. 단일 PLE/model과 allowlist 격리 cache는 V096의 제한적 별도 CLI만 허용. full/keep-models/PLE-only apply 차단.
- Network/rootfs/image 시험은 별도 빈 disposable daemon에서만 수행. Volume trial은 새 volume 사용. 시험 자원 자동 삭제 금지.
- Cache/venv 격리 및 user AI service 상태 변경은 독립 제한 CLI. 시스템 서비스/커널/mount/SSH/network 설정 자동 변경 금지.
- 실패, 조회 오류, drift, 불완전 journal은 차단. 외부 writer 및 경쟁 상태를 완전히 배제하지 못한다.
- Backup/report는 로컬 무결성 자료이며 원격 인증이 아니다. 비밀정보 포함 가능, 공유 금지.
- GATES_OBSERVED는 승인 아님. 실장비 검증 전 운영 데이터 변경 금지 권고. 전체 릴리스 NOT_CERTIFIED.
