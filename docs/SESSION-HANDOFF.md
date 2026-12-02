# Permanent handoff v0.9.6
Repository kjlee-inlct/dgx-spark-clean-reset, main. Fetch current HEAD and CI before work.
Read README, ROADMAP, FEATURE-MATRIX, SAFETY-CONTRACT, TEST-PLAN, RECOVERY-PROCEDURE, DGX-ACCEPTANCE, RELEASE-CHECKLIST, V096.
Current source: review wizard; image-only conditional deletion; volume backup/trial/drift; network recreate trial (limited); rootfs export/import trial (not full container); bind inventory; host evidence/backup.
No DGX access or real Docker recovery evidence yet. Operator first step: bash scripts/preflight.sh; review sensitive reports before sharing.
Host single-file/cache reclaim implemented with limited operator maintenance attestation; next v0.9.7 settings rollback; remaining Docker complete recovery and writer fencing must remain tracked, not silently marked done. v0.9.7 settings, v0.9.8 integration, v0.9.9 acceptance.
Do not expand delete scope based on mocked tests or local report alone. No automatic reboot. Commit source/tests/docs and verify CI exact SHA.

## 2026-12-02 field review continuation
See [FIELD-REVIEW-20261202.md](FIELD-REVIEW-20261202.md) for operator menu 01–18 results, all 40 candidate decisions, and remaining blockers. FEATURE_FREEZE; no version bump or expanded deletion permissions. Verify exact current HEAD and CI; affected field retest and evidence gathering precede B/R/Q/S/V/L. User cleanup NOT_RUN, production NOT_CERTIFIED. No actual deletion without distinct operator approval.

Wizard-first correction: [WIZARD-EVIDENCE-20261202.md](WIZARD-EVIDENCE-20261202.md) supersedes earlier CLI substitution decisions for collection/UX. All 40 remain Wizard requirements; implementation and evidence status separate. No apply scope expansion.

Third Wizard correction: see latest section of WIZARD-EVIDENCE-20261202.md. Review-only evidence/gate features remain distinct from destructive execution; new privileged path explicitly opt-in. Exact SHA CI and real-device collection required.

UX-012 recovered: default vs attached network blockers, fixed. Latest Wizard review code and remaining real-device/contract blockers are indexed in WIZARD-EVIDENCE-20261202.md and WIZARD-CANDIDATE-MATRIX.md. No raw field logs or deletion.

## Wizard-first field handoff (latest)
Use WIZARD-CANDIDATE-MATRIX.md and WIZARD-EVIDENCE-20261202.md as the current candidate record. UX-012 identified and fixed. The Wizard review path supports automatic private reports, selected resource and root review, target-specific privileged observation by explicit opt-in, and fresh intent gate diagnostics. New branch CI must be checked at exact SHA; real DGX acceptance pending. Use the existing checkout when possible (without discarding tracked work) to retain historical reports/backups. Review source before privileged observation. Actual cleanup/discard execution and production certification remain blocked. After relevant Wizard source regression, collect missing device evidence; then auxiliary menus. No broad new feature release.

Field evidence continuation: menu 14/15 evidence binds refreshed exact target and writer observations to the selected local intent digest. Menu 09 adds independent lsof/FD mode; menu 13 adds fixed service properties. Existing apply scope unchanged. Targeted field tests required; do not generate more features absent specific defects or field evidence.
