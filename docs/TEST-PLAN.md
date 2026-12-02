# v0.9.6 시험 계획
CPU: bash tests/test_dry_run.sh; python3 -m unittest discover -s tests -v. CI는 정확한 commit SHA로 확인.
격리 시험: image load, volume roundtrip 및 drift, network recreate, rootfs import. 운영 daemon 사용 금지(rootfs/network/image는 별도 빈 daemon).
실패 시험: 백업 손상, 잘못된 daemon, 보호 대상, 연결된 network, 잘못된 IPAM, journal intent 중단, dependency drift.
DGX: preflight, 실제 PLE mapping/namespace 조사, GPU/CUDA/SSH/Dashboard 및 NVIDIA runtime 확인, postflight. 수동 재부팅은 별도 승인.
각 결과에 SHA, 장비/daemon 식별, 명령, exit code, evidence path, PASS/FAIL/UNVERIFIED/NOT_RUN 기록.
현재 실제 Docker/DGX 시험 NOT_RUN. 운영 데이터 삭제 시험 금지.

## v0.9.5 CI correction
Initial CI run 46774664605 failed in test_import_same_daemon: incomplete mocked archive entry lacked file and artifact mock. Corrected fixture preserves original daemon rejection assertion; no production gate weakened.

Host reclaim: dry-run no unlink, mmap block, backup mismatch, filesystem separation, journal interruption, cache allowlist and symlink/hardlink rejection. 실제 회수 시험은 별도 시험 파일로만 수행; NOT_RUN.

Temporary-file apply regression: real unlink/rmtree on isolated test fixtures with mocked backup/usage gates; drift blocks unlink. Not a hardware or complete gate test.
