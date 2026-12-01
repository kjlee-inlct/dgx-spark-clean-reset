# v0.9 수용 상태
P0: 통합 inventory 및 baseline/postflight 수집 도구 구현.
P1: 제한된 이미지/volume/단일 파일 백업 및 복구 도구 구현. 별도 빈 daemon image load 시험 CLI 추가; 실제 시험 NOT_RUN. Container 완전 복구 및 모델 디렉터리 백업 미완.
P2: 사용자 서비스 복구; 시스템 서비스 변경 차단.
P3: 기존 Wizard 이미지 삭제 게이트 유지. container/volume/network 삭제 차단.
P4: PLE 분석 및 단일 파일 복원; 삭제 차단.
P5: cache/venv 격리, live 설정 원복 미구현.
P6: 수동 재부팅, boot ID 전후 비교 도구 구현.
P7: baseline 비교 및 보고서. 현재 장비와 factory baseline 구분.
P8: CPU/mock 테스트. 실제 DGX 수용 NOT_RUN.
v1.0: 실장비 증거 검토 및 미완 기능 해결 이후. Production NOT_CERTIFIED.
