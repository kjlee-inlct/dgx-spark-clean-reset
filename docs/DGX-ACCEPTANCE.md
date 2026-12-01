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
