# DGX Spark Clean Reset (v0.9.4)
DGX OS, NVIDIA 드라이버, CUDA, SSH 및 네트워크를 유지하는 audit-first 정리 도구.

## 시작
```bash
bash manager.sh
bash audit.sh
bash backup.sh
bash verify.sh
```
메뉴는 조회/계획 전용이다. Docker 실제 적용은 Wizard에서만 가능하다. 기존 개별 CLI는 계획 전용이다.
```bash
bash manager.sh docker volume example_data
python3 wizard.py --help
bash manager.sh file ple /home/USER/model.ple
bash manager.sh service ollama.service
bash manager.sh plan --keep-models
```
--apply는 대화형 승인 필요. Docker는 로컬 소켓만 사용하며 강제 삭제하지 않는다.
파일은 일반 사용자 HOME의 검토된 단일 파일만 같은 디렉터리 아래 격리한다.
lsof 및 운영자의 전체 매핑 확인이 필요하다. 격리는 공간을 확보하지 않으며 수동 복원/삭제가 필요하다.
다른 사용자 프로세스 확인은 일반 사용자 lsof만으로 보장되지 않는다.
서비스 적용은 이름이 허용된 user systemd unit만 가능하다.
시스템 서비스, 커널 변경, 일괄 초기화 및 재부팅은 자동 실행하지 않는다.
기존 clean.sh는 호환용 개별 Docker 삭제 및 계획 스크립트다.
backup.sh는 일부 설정만 백업한다. Docker volume/모델/Git 작업은 별도 백업 필요.
restore.sh는 검증 및 수동 복구 안내만 한다.
config.conf는 설명용. reports/ backups/ logs/는 민감 정보 포함 가능, 공개 금지.

## 검증
```bash
bash tests/test_dry_run.sh
python3 -m unittest discover -s tests -v
```
DGX 실장비 미검증. 전체 자동 초기화는 운영 수용 전 BLOCKED.

## v0.3
명시적 Docker 일괄 계획, 스냅샷 비교, 격리 복원/삭제 CLI 추가. 사용법 및 제한: [docs/V03.md](docs/V03.md).

## v0.4
정밀 조사 및 백업 비교: [docs/V04.md](docs/V04.md). Python 3.11+ 권장(백업 비교에 필요).

## v0.5
통합 Wizard: `python3 wizard.py`. 선택한 Docker 대상 실행만 지원하며 전체 초기화는 아직 제한된다. [사용법 및 제한](docs/V05.md).

## v0.6
호스트 캐시/venv 격리, 로컬 사용자 서비스 상태 복구, 설정 staging 및 기존 삭제 경로 제한. [사용법 및 제한](docs/V06.md). 이전 버전의 apply 예시는 v0.6 정책으로 대체된다.

## v0.7
실제 Docker 이미지 archive 및 단일 PLE/모델 파일 백업, 복원, 삭제 게이트 추가. 컨테이너/volume/network 삭제는 복구 구현 전 차단. [사용법 및 제한](docs/V07.md).

## v0.8
제한된 local volume archive/새 volume 복원 시험 및 container rootfs export 도구, mocked engine 통합 테스트 추가. [사용법](docs/V08.md), [안전 계약](docs/SAFETY-CONTRACT.md), [실장비 수용](docs/DGX-ACCEPTANCE.md). 삭제 허용 범위는 v0.7과 동일.

## v0.9
실장비 읽기 전용 수집: `bash scripts/preflight.sh`. 전후 비교: `bash scripts/postflight.sh BASELINE_JSON`. 별도 빈 시험 daemon 이미지 load 도구 및 릴리스 체크리스트 추가. [실장비 수용](docs/DGX-ACCEPTANCE.md), [인수인계](docs/SESSION-HANDOFF.md).

## v0.9.1
Volume helper 수정, 모델 저장소 조사 및 독립 모델 트리 백업/복원. [사용법과 제한](docs/V091.md).

## v0.9.2
Image load 증거 필수, Volume drift 조사, Container/Network 복구 제약 조사. [사용법과 제한](docs/V092.md).

## v0.9.3
Namespace 및 PLE 의존성 증거, 격리 데이터 회수 검토, 파일시스템 변화 및 설정 출처 후보 조사. [사용법 및 제한](docs/V093.md). 실제 purge/live 원복 차단 유지.

## v0.9.4
통합 검토 메뉴: `python3 wizard.py`; 전체 보고서: `python3 wizard.py review reports/review.json`. [사용법 및 제한](docs/V094.md). full/keep-models 적용 차단. 실제 전체 초기화 미완.
