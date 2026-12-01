# Permanent handoff v0.9.5
Repository kjlee-inlct/dgx-spark-clean-reset, main. Fetch current HEAD and CI before work.
Read README, ROADMAP, FEATURE-MATRIX, SAFETY-CONTRACT, TEST-PLAN, RECOVERY-PROCEDURE, DGX-ACCEPTANCE, RELEASE-CHECKLIST, V095.
Current source: review wizard; image-only conditional deletion; volume backup/trial/drift; network recreate trial (limited); rootfs export/import trial (not full container); bind inventory; host evidence/backup.
No DGX access or real Docker recovery evidence yet. Operator first step: bash scripts/preflight.sh; review sensitive reports before sharing.
Next v0.9.6 host/PLE reclaim; remaining Docker complete recovery and writer fencing must remain tracked, not silently marked done. v0.9.7 settings, v0.9.8 integration, v0.9.9 acceptance.
Do not expand delete scope based on mocked tests or local report alone. No automatic reboot. Commit source/tests/docs and verify CI exact SHA.
