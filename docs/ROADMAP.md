# 수용 기준 및 로드맵
- P0: read-only audit; 권한 부족/timeout을 미확인으로 기록. 실제 PLE 경로 및 서비스 확인.
- P1: 설정, 모델, Docker volume, Git 미커밋 작업 별도 백업 및 복구 검증.
- P2: 정확한 AI 서비스만 종료/자동 시작 차단. NVIDIA 기본 서비스 보호.
- P3: 로컬 Docker 명시적 대상만 삭제; 공유 볼륨 및 bind mount 보호. v0.1 개별 삭제 구현, 일괄 삭제 미구현.
- P4: PLE 실제 파일, mmap, page cache, 마운트, 모델 캐시 조사. 매핑 해제 후 명시적 파일 목록으로 정리하는 기능은 후속 개발.
- P5: sysctl, hugepages, GRUB, fstab, systemd 사용자 변경분을 기준 백업과 비교 후 원복. 자동 원복 금지.
- P6: 운영자 승인 후 재부팅. 자동 reboot 금지.
- P7: GPU, CUDA, container GPU, SSH, 네트워크, DGX Dashboard 및 잔존 데이터 검증. 미확인 항목은 PASS 처리하지 않는다.

v0.1은 P0 및 P3 일부 구현, P1/P7 부분 구현. 나머지는 BLOCKED: 실장비 증거 필요.
PLE라는 이름만으로 파일을 삭제하거나 커널 설정을 변경하지 않는다.
실장비 테스트는 운영자가 실행하며 CI는 가짜 환경/문법 검증만 수행한다.
