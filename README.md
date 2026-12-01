# DGX Spark Clean Reset (v0.1)
DGX OS를 재설치하지 않고 AI 실험 환경을 정리하기 위한 audit-first 도구.
NVIDIA 드라이버, CUDA, Docker Engine, SSH, 네트워크, 사용자 소스는 기본 보호한다.

## 사용 순서
```bash
bash audit.sh
bash verify.sh
bash backup.sh
bash clean.sh --docker-only
bash clean.sh --ple-only
```
기본은 dry-run. config.conf를 참고해 검토한 대상을 개별 지정한다.
Docker 삭제 예: `bash clean.sh --docker-only --container FULL_CONTAINER_ID --apply`.
이미지, 볼륨도 각각 --image, --volume으로 지정한다. --apply는 터미널에서 확인 문자열을 요구한다.
컨테이너는 먼저 운영자가 정상 종료해야 한다. 볼륨은 별도 백업 필수.
PLE 파일은 발견만 한다. 실제 파일 매핑, 서비스, 마운트, 소유권 확인 전 자동 삭제하지 않는다.
--full 및 --keep-models는 계획 전용이며 apply는 차단된다.
backup.sh는 시스템 설정 일부만 백업하며 모델/볼륨/소스의 완전한 백업이 아니다.
restore.sh는 백업 검증 및 수동 복구 안내만 제공한다.
reports/ backups/는 민감할 수 있으므로 외부 공유 전 검토한다.

## 상태
v0.1: 조사, 개별 Docker 삭제, 설정 백업, 검증 기반. DGX 실장비 미검증.
상세 수용 기준은 docs/ROADMAP.md 참조.
