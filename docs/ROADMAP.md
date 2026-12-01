# v0.8 수용 상태
P0: 통합 inventory 및 정밀 조사.
P1: 이미지/단일 파일 백업, 제한된 로컬 volume archive/새 volume round-trip 도구, container rootfs export 구현. 실제 Docker 복구 시험 NOT_RUN.
P2: 로컬 사용자 AI 서비스 상태 복구; 시스템 서비스 변경 차단.
P3: Wizard 이미지 삭제 게이트 유지; volume/container/network 삭제 차단.
P4: PLE 분석 및 단일 파일 백업/복원; 삭제 차단.
P5: cache/venv 격리, live 설정 원복 미구현.
P6: 수동 재부팅.
P7: 전후 비교 및 보고서, NOT_CERTIFIED.
P8: mocked engine 통합 테스트, journal 및 lock 검증 추가. 전체 호스트 통합 실행 미구현.
v0.9: DGX 실장비 수용, 실제 image/volume 복구 시험, PLE 조사 및 정책 조정.
v1.0: 운영 수용 이후. 전체 초기화 BLOCKED.
