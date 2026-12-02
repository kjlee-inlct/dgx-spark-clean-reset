# v0.9.6 복구 절차
1. 변경 중단. journal intent만 남은 작업은 자동 재실행하지 않는다.
2. 원본 plan, settings/data backup, evidence, report 보존. SHA256 검증.
3. Image: 별도 빈 daemon에서 acceptance.image_trial. Volume: 새 trial volume으로 roundtrip. Network: 별도 빈 daemon에서 network_trial. Container: rootfs_trial은 import까지만, 원본 재생성 아님.
4. 호스트 단일 파일/모델 트리는 새 경로에 복원. cache/venv는 기존 quarantine 로그에 근거하여 복원. 덮어쓰기 금지.
5. 설정은 settings_stage로 별도 추출 후 관리자 검토. 실제 live 원복 자동화 없음.
6. 원본 운영 서비스 복구는 외부 의존성 및 설정 검토 후 별도 승인. postflight로 상태 비교.
시험 자원 자동 삭제 없음. 완전 복구 미확인 대상의 원본 삭제 금지.

단일 파일 purge 후에는 external backup의 restore-host 사용. Cache purge는 백업 없는 재생성 전용; 복원 불가. 중단 세션 자동 재개 금지.
