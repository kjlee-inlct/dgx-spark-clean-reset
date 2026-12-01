# v0.9.x 보강 로드맵
v0.9.1: volume helper 결함 수정, PLE/model 경로 후보 조사, 독립 모델 트리 내용 백업/복원, CPU 검증.
v0.9.2: 실제 image/volume 복원 증거 계약, volume 삭제 전 데이터 drift 검증, container 재생성 계약 및 시험.
v0.9.3: 호스트 격리 공간 회수, PLE 매핑 및 외부 writer 검증, 사용자 설정 변경 provenance.
v0.9.4: 통합 Wizard 및 안전성 회귀, 복구/실장비 수용.
실장비 없이 공장 기본값, 전역 PLE 미사용, 시스템 서비스 제거 안전성을 인증하지 않는다.
현재 image-only 삭제 게이트 유지. Container/volume/network/PLE 삭제, live kernel/mount 원복, full reset BLOCKED.
