# v0.6 수용 상태
P0: 통합 inventory 및 정밀 조사 구현.
P1: 설정 백업 checksum 및 검토용 staging 구현; 실제 Docker/model 데이터 백업 미구현.
P2: 사용자 로컬 AI 서비스 상태 capture/stop/restore 구현; 시스템 서비스 적용 차단.
P3: Docker 변경 경로 Wizard로 통합; 기본 후보 보호 및 의존성 검증 유지.
P4: PLE 분석 및 기존 격리 복원 유지; 신규 파일 격리/영구 삭제 적용은 전역 근거 부족으로 차단.
P5: 제한된 사용자 캐시/venv 격리와 복원 구현; 실제 공간 회수, Conda, live kernel/mount 원복 미구현.
P6: 수동 재부팅.
P7: 전후 비교 및 기본 verify 보고서; overall NOT_CERTIFIED.
P8: Wizard Docker 실행 유지; 호스트 CLI 독립, 통합 실행 미구현.
v0.7 실제 백업/복구, v0.8 통합 안전 검증, v0.9 DGX 실장비, v1.0 운영 수용 이후.
