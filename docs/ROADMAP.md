# v0.7 수용 상태
P0: 통합 inventory 및 정밀 조사.
P1: 설정 백업, staging, Docker 이미지 archive 및 단일 호스트 파일 백업/복구 구현. 컨테이너/volume/network metadata만 지원; 실제 데이터 복구 미구현.
P2: 로컬 사용자 AI 서비스 상태 복구; 시스템 서비스 변경 차단.
P3: Wizard 계획과 데이터 백업 게이트 연결. 이미지 archive 검증 통과 대상만 실행 가능; 그 외 차단.
P4: PLE 분석, 단일 파일 백업 및 복원; 삭제 차단.
P5: 사용자 cache/venv 격리, live 설정 원복 미구현.
P6: 수동 재부팅.
P7: 전후 비교 및 보고서, NOT_CERTIFIED.
P8: Wizard Docker 실행 제한적; 호스트 통합 실행 미구현.
v0.8: fake Docker 실행/실패/재개 통합 테스트, 실제 volume/container 백업 계약 및 복구 시험, 안전성 보강.
v0.9: DGX 실장비, v1.0 운영 수용 이후.
