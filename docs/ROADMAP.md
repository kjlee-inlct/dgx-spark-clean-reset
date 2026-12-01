# v0.9.x 보강 로드맵
v0.9.1: volume helper 수정, 저장소 탐색, 독립 모델 트리 백업/복원 구현.
v0.9.2: image load 증거 삭제 게이트 연결, volume round-trip 증거 및 read-only drift 비교, container/network 복구 제약 조사 구현. 실제 복원 시험 NOT_RUN. 완전 재생성, bind mount 백업 및 build cache 정리 미완.
v0.9.3: 호스트 격리 공간 회수, PLE 매핑 및 외부 writer 검증, 사용자 설정 변경 provenance.
v0.9.4: 통합 Wizard 및 안전성 회귀, 복구/실장비 수용.
현재 image-only 삭제 게이트에 별도 시험 daemon load 증거 필수. Container/volume/network/PLE 삭제, live kernel/mount 원복, full reset BLOCKED.
