# v0.2 수용 상태
- P0: audit 및 대화형 디스크/메모리 조회 구현; 실제 PLE 매핑 및 전체 마운트 조사 미완.
- P1: 일부 설정 백업 및 checksum 검증; 모델/volume/소스 백업 미완.
- P2: 허용된 사용자 AI unit disable/stop 구현; 시스템 unit 및 자동 시작 경로 전수 조사 필요.
- P3: 개별 Docker container/image/volume/network 삭제 구현; 전체 일괄 삭제 및 기본 리소스 식별 미완.
- P4: HOME 내부 검토된 PLE/model 일반 파일 격리 구현; 전체 프로세스 매핑 확인, 외부 경로 및 실제 공간 회수 미완.
- P5: 커널 설정 조회, 수동 비교 안내; 원복 자동화 미구현.
- P6: 운영자 재부팅만 허용.
- P7: 기본 verify 및 JSONL 작업 기록; 초기화 전후 정량 비교 및 실장비 수용 미완.
메뉴 1~10/B/R/V/L/0 구현. 전체 실행은 계획 전용.
CI는 CPU 안전성 테스트만 검증한다. 운영 릴리스는 BLOCKED.
