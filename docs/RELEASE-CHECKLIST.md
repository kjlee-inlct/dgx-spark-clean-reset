# v0.9.5 Release checklist
- Exact source SHA / CI: verify from GitHub Actions.
- DGX baseline, GPU runtime, remote SSH, Dashboard, reboot/postflight: NOT_RUN.
- Image load, volume roundtrip/drift, network recreation, rootfs import: NOT_RUN on real Docker.
- Container full recreation, bind data backup, volume/network deletion, build cache cleanup: incomplete.
- Model tree content backup implemented (limited); full metadata and atomic snapshot not certified.
- PLE global quiescence, factory provenance: UNVERIFIED.
- Host purge/live settings recovery/full reset: BLOCKED.
- Production: NOT_CERTIFIED. No local report independently certifies hardware.
See FEATURE-MATRIX.md, TEST-PLAN.md, SAFETY-CONTRACT.md and DGX-ACCEPTANCE.md.
