# v0.9.6 field review — 2026-12-02
FEATURE_FREEZE: discovery/diagnostic correction only. No expanded deletion permission. Baseline c9a291d567791a731852fd5a7fefdf1fcf62dc9d, CI success on baseline. Field results below are operator handoff observations, not independent hardware certification.

Menus 01–18 executed: 7 PASS (01–05,07–08), 10 PARTIAL (06,09–11,13–18), 1 BLOCKED (12). B/R/Q/S/V/L NOT_RUN. User cleanup NOT_RUN; product NOT_CERTIFIED. No actual deletion or device access by reviewer. New tests require exact-SHA CI and affected field retest.

## Candidate decisions
FIX means source correction included in this proposed change, not field acceptance.
ALREADY_SUPPORTED means use existing contract; DEFER means no feature expansion; NEED_EVIDENCE means unresolved. NOT_A_BUG refers to intentional scope/safety restriction. All IDs preserved.

| ID | Source / observation | Decision / action |
|---|---|---|
| UX-001 | workbench MENU uses two-digit numbers | ALREADY_SUPPORTED; single-digit normalization deferred |
| UX-002 | workbench.show full JSON | DEFER; local reports/targeted CLI before UI expansion |
| UX-003 | image_plan explicit save path | DEFER; verify existing plans first |
| UX-004 | dispatch explicit full ID | DEFER; exact selection retained |
| UX-005 | inventory does not show image tags | DEFER; inspect exact IDs independently |
| UX-006 | menu catches invalid input and returns | DEFER; no retry redesign |
| UX-007 | B asks backup path, L lists reports | DEFER; use existing L after evidence |
| UX-008 | MODES/gate identify backup conditions | ALREADY_SUPPORTED; detailed workflow in SAFETY-CONTRACT/V096 |
| UX-009 | backup verification is downstream | DEFER; no gate relaxation |
| UX-010 | CLI + menu may both print BLOCKED | NEED_EVIDENCE; missing Conda corrected separately |
| UX-011 | network full ID selection | DEFER; network protected |
| UX-012 | historical menu 07 review: default network and attached network blockers not distinguished | FIX; distinct diagnostic blockers in recovery/docker_recreate.py |
| UX-013 | namespace CLI target explicit | ALREADY_SUPPORTED; known target paths and --root |
| UX-014 | single-file reclaim contract | NOT_A_BUG; batch deletion deferred |
| UX-015 | namespace permissions | FIX (diagnostic only); privilege/coverage remain unresolved |
| UX-016 | image_plan accepts whitespace only | FIX; comma or whitespace prompt and parser |
| UX-017 | blocked modes lack CLI navigation | FIX; help only, no execution |
| FUNC-001 | engine and SAFETY-CONTRACT image-only recovery | NEED_EVIDENCE; distinct disposal contract requires review, no bypass |
| FUNC-002 | policy name regex, shared image protection | FIX OpenWebUI explicit protection; NEED_EVIDENCE for exact AI protection conflict; no relaxation |
| FUNC-003 | namespace/scan visible scope | NEED_EVIDENCE; targeted elevated observation |
| FUNC-004 | engine backup_digest / backup_gate | NOT_A_BUG for incomplete manual backup; NEED_EVIDENCE official compatibility |
| FUNC-005 | scan complete always false | NOT_A_BUG; FIX diagnostic FD scope; no global absence proof |
| FUNC-006 | scan catches fd OS errors | NEED_EVIDENCE; race handling must not hide permission or identity gaps |
| FUNC-007 | namespace observe complete false | NOT_A_BUG; visible coverage is not global proof |
| FUNC-008 | storage_discovery extension-only files | FIX structural HF SHA blob discovery; not reclaim permission |
| FUNC-009 | storage_discovery --root repeatable | ALREADY_SUPPORTED explicit roots; auto-mount traversal DEFER |
| FUNC-010 | missing default roots become errors | DEFER pending root provenance; explicit root errors preserved |
| FUNC-011 | ple_analyzer substring false positives | FIX token boundary / suffix |
| FUNC-012 | storage_discovery compile cache misclassification | FIX known vLLM cache path classification |
| FUNC-013 | cache_cleanup missing HF caches | FIX observation-only roots, no allowlist changes |
| FUNC-014 | du estimates not exclusive reclaim | NEED_EVIDENCE actual blocks and links; no deletion guarantee |
| FUNC-015 | conda_discovery missing PATH binary | FIX NOT_AVAILABLE, deletion BLOCKED |
| FUNC-016 | menu12 Conda only | DEFER; Python/venv not assessed; separate CLI help |
| FUNC-017 | service unknown classification | NEED_EVIDENCE exact unit ownership; retain unknown services |
| FUNC-018 | service/runtime/startup linkage | NEED_EVIDENCE, separate read-only correlation |
| FUNC-019 | custom image-only apply | NOT_A_BUG; existing CLI limits, no integrated deletion expansion |
| FUNC-020 | planner.validate policy/daemon/identity + engine per-item check | ALREADY_SUPPORTED; field plan file and gate verification needed |
| FUNC-021 | workbench accepts space-separated selection | FIX comma and explicit prompt; image-only retained |
| FUNC-022 | namespace evidence not execution authority | NOT_A_BUG; NEED_EVIDENCE for fresh target evidence, no stale reuse |
| FUNC-023 | keep-models planner network-only review, engine blocks apply | DEFER; no network removal |

## Remaining blockers and next work
- Container removal and complete model tree removal unsupported; explicit disposal policy unresolved. Existing file reclaim requires external filesystem backup, supported extension, quarantine, all Docker stopped, and other checks. HF extensionless discovery is not file reclaim support. Cache purge also requires all Docker stopped and link-safe quarantine; OpenWebUI/Portainer must be preserved. Do not weaken gate, stop services or delete anything without separate operator approval.
- Confirm local HEAD and existing plan files/hashes. Review actual protection and stopped AI container/image references, mounts and restart policies. Confirm four known model roots and two cache roots, allocation, links and Git/mount boundaries; no broad recursive removal. Target-specific administrator namespace evidence for two large blobs; distinguish scan errors and race; no global certification.
- Retest affected menus 09/10/11/12/14/15/16–18 as relevant, not all previous menus. B/R/Q/S/V/L only after candidate/evidence stage. R invokes restore CLIs without --apply; do not add --apply. Verify actual backup, not fabricated manifests.
- Existing CPU 89/89 is baseline only; new regression file tests field fixes with temp files/mock Docker. Record exact SHA CI result separately. Keep v0.9.6 and NOT_CERTIFIED. No sensitive logs or local identities in this document.
