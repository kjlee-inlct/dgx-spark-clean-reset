# 안전 계약
- 삭제는 명시적으로 선택한 Wizard 대상만 허용. 기본은 dry-run.
- 이미지 archive checksum 및 plan/daemon 연결 검증 필수. 실제 복구 인증과 동일하지 않다.
- Volume/container/network/PLE 삭제는 BLOCKED. trial은 새 volume만 생성하고 자동 삭제하지 않는다.
- 시스템 설정, NVIDIA 기본 환경, SSH 및 네트워크 변경은 자동 수행하지 않는다.
- 조회 실패, 대상 변경, 불완전 journal은 재개 차단.
- 운영자 승인 및 시스템 정지 확인은 필수이나 외부 프로세스와 경쟁 상태를 제거하지 않는다.
- 백업/저널은 사용자 소유 로컬 파일이며 신뢰 경계 밖 공격자에 대한 인증 수단이 아니다.

## v0.9.4
Only explicit custom/docker-only image plans can apply, with matching restore evidence. Full/keep-models/PLE-only apply blocked. Menu never applies changes. GATES_OBSERVED is not authorization.
