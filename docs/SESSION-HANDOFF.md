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

## 2026-12-03 cumulative evidence closure and acceptance baseline

This section is the permanent continuation point for the 2026-12-03 field review. It supplements, and does not erase, the earlier 2026-12-02 decisions. The candidate matrix is the authoritative per-ID acceptance register. Preserve all existing IDs and historical decisions. The checked-in matrix currently contains UX-001–017 and FUNC-001–023 (40 entries). Do not invent UX-018+ or FUNC-024+ from conversation summaries; add IDs only when a source-backed candidate is recorded. FUNC-041 is withdrawn and must never be reused if it appears in a later historical source. FUNC-042 is tentative only if supported by its original source; it is not part of the current 40-entry matrix.

### Evidence ledger (operator-provided reports; no raw reports committed)

| Evidence | Report / timestamp | SHA256 | Scope and observed result | Limitation / disposition |
|---|---|---|---|---|
| Menu 16 report selection | Operator terminal transcript, 2026-12-03 | n/a | Prompt said "space/comma separated"; inputs `1, 2`, `1,2` repeatedly returned Invalid selection | Confirmed prompt/parser contract mismatch. Fix selector cardinality and parser consistently; see UX-016. |
| Menu 17 Keep-models | `reports/17-mode-20261203T025745Z-47c0552a.json` | Not present in the retained transcript; do not invent | Inventory 6; Docker review 24; modes 5; host cleanup 8. Docker classification: BLOCKED 7, PROTECTED 11, IN_USE 4, BACKUP_REQUIRED 2. Overall NOT_CERTIFIED / authorization BLOCKED / execution_plan false | Review evidence only. Do not infer model-tree preservation certification or writer absence. |
| Menu 09 ordinary namespace | `reports/09-namespace-20261203T062255Z-9e2cf315.json` | `28cd6f5f9fbaa67930593f0a5abea595b517ab99d9eab236384e6941178de576` | 61 selected targets; effective_uid 1001; visible PID namespace; authorization BLOCKED; complete false. First 20 target summaries displayed. Typical target: maps_pids_read 379/442, fd_pids_read_without_errors 91/442, permission errors 547–549, race possible 1; maps/fd matches 0; lsof NOT_OBSERVED | Summary is truncated, not the full 61-target detail. Zero matches and NOT_OBSERVED do not prove no Writer. |
| Menu 09 privileged namespace | `reports/09-namespace-privileged-20261203T063013Z-1fbc21ff.json` | `0bcc68daa3cf716c9e12a03fa8b420bb8f7fba4e13d72a861ef6b2234c90d56e` | 61 selected targets; effective_uid 0; visible PID namespace; authorization BLOCKED; complete false. Permission errors absent in displayed summaries; maps/FD reads near 459/459 and 458/459; maps/fd matches 0; lsof NOT_OBSERVED | Privilege improved readability but did not establish global namespace coverage or Writer absence. Race remained: generally 1, 31 for target suffix `610a8500f6bb59f5...`, 3 for `a494e019ca150221...`. |
| Menu 18 Full Reset | `reports/18-mode-20261203T063341Z-6415e71f.json` | `0dd0efde1a0254ca27a1bb2dc6a4b778aa43ae136438dbff68159592d576bba7` | Inventory 6; Docker review 24; modes 5; host cleanup 8; BLOCKED 7, PROTECTED 11, IN_USE 4, BACKUP_REQUIRED 2; NOT_CERTIFIED; authorization BLOCKED; execution_plan false | Correct fail-closed result. No cleanup, stop, restart, or apply was performed. |
| Menu 16 prior local reports | `reports/16-mode-20261203T023108Z-76613614.json`, `reports/16-mode-20261203T023450Z-3f19d87b.json` | Not supplied in retained transcript | Report-selection UX issue occurred while selecting reports | Preserve as historical reports; do not infer their contents beyond retained transcript. |
| Menu 10 storage selection source | Operator transcript, 2026-12-03 | n/a | Actual 61 selected indexes: 161–188 = 28 Host OrcaRouter cache files; 189–190 = 2 Workspace RadixArk files; 193–222 = 30 Workspace OrcaRouter cache files; 223 = 1 BF16 MTP recipe-view file | Correct prior selection-range explanation. This is not a complete Host-vs-Workspace OrcaRouter 1:1 comparison. Do not infer inode/hardlink equivalence. |

### Evidence interpretation rules

1. `maps=0`, `fd=0`, empty PID lists, or `lsof=NOT_OBSERVED` are not proof of Writer absence.
2. A privileged run with effective UID 0 is still limited to its observed PID namespace and collected mount/process scope. It is not global host certification.
3. `complete=false` and authorization BLOCKED remain authoritative even when permission errors disappear.
4. Race, permission, vanished PID, unreadable FD, unsupported namespace and command-not-observed are distinct outcomes; never collapse them into "unused".
5. The namespace report's displayed 20 summaries are not the complete 61-target record. Do not claim a complete per-target audit from terminal excerpts.
6. The 61 selected paths were not 30 Host OrcaRouter + 30 Workspace OrcaRouter + one recipe alone: the actual list included 2 Workspace RadixArk files and 28 Host OrcaRouter files. Preserve this correction.
7. Menu 17/18 resource classifications are review findings, not deletion authorization. Preserve BLOCKED/PROTECTED/IN_USE/BACKUP_REQUIRED semantics.
8. The stopped `qwen38-flash` observation included an HF cache RW bind and `unless-stopped` restart policy. Treat it as a potential future writer/dependency; this is not proof that it was actively writing during observation.
9. Report hashes above are those supplied in operator transcripts. Menu 17 hash was not retained; do not fabricate it. Raw reports may contain private host details and must not be committed.
10. Current branch source HEAD, local DGX checkout HEAD/worktree, and a fresh on-device hash recomputation were not independently verified in this documentation task.

### Final candidate classification

Use two independent fields:
- Implementation/evidence status: SOURCE, PARTIAL, EVIDENCE, DEFERRED, or NOT_A_BUG as already used in the matrix.
- Final review class: CONFIRMED_DEFECT, PARTIAL_DEFECT, EVIDENCE_GAP, DEFERRED, or INTENTIONAL_SAFETY.

Confirmed field defect: UX-016 is a mismatch between the report selector's advertised comma/space-separated cardinality and its observed rejection of `1,2` / `1, 2`. Do not label the general multi-file selector broken: menu 09 accepted a comma-separated 61-target selection. Correct the report selector contract specifically.

Core evidence gaps: FUNC-003 (global Writer coverage), FUNC-004 (independent backup/restore proof), FUNC-006 (race consistency), FUNC-014 (cross-root file identity and exclusive reclaim), FUNC-018 (process/container/service/startup ownership), FUNC-022 (fresh target evidence is not global authorization), and FUNC-002/FUNC-023 (exact AI/model protection and preservation provenance). These are not all source-code defects; they are acceptance blockers.
Intentional safety restrictions: FUNC-007 (visible namespace is not global proof), FUNC-013 (HF cache observation-only), FUNC-019 (no unified destructive apply), FUNC-021 (review may select multiple resources but deletion remains limited), FUNC-022 (evidence is not execution authority), FUNC-023 (keep-models remains review-only), UX-011 (network protection). Keep these restrictions.
Do not state "40 defects confirmed". The matrix contains 40 tracked candidates with mixed classifications and acceptance states.

### Release / operating decision

- v0.9.6 remains FEATURE_FREEZE for destructive scope.
- Menus 17 and 18 remain NOT_CERTIFIED / BLOCKED; execution_plan false.
- User cleanup remains NOT_RUN. No container stop, Docker restart, file deletion, cache purge, or host cleanup is authorized by these reports.
- No new privileged observation is authorized by this handoff. Obtain explicit fresh operator consent before any additional elevated observation.
- Next code phase is documentation-led, source-only remediation of the specific acceptance failures in the matrix. No version bump or deletion-scope expansion until approved.
- Every code change must add/update CPU and Fake-Docker regression tests, run exact-SHA CI, then retest only affected DGX menus under operator direction.
- Do not commit raw local reports, tokens, environment variables, command lines, or sensitive host identifiers.


## Source remediation — UX-016

Baseline branch HEAD `8a0c5ace0bfded0329924f8d756dc71e67aecee7`, push CI run 47052792731 success. Single report/backup/session selectors retain single cardinality and now advertise exactly one listed number; comma or multiple numbers produce a singular retry message. Multi-target selection remains unchanged. Regression tests cover single retry, duplicates, range, cancellation, and 61-target selection. Test commit `b51c5135e7a5a939c7f3721b67fc9c0c99d0579b`; fix commit `cc27ae5f3dd2114825c4cbfe015b1f4846154ec4`. CI and field acceptance must be checked separately; no cleanup authority or version change. WP1 shared PID scan and race coverage remain open.

Menu 17 hash correction: operator handoff supplies terminal-reported SHA256 `3f0ec0decf5776148357a250d06600af4fd0c8cf2b7e3b344b56ff08042a6cb6`; independent recomputation from original local report remains UNVERIFIED.

## WP1 race-observation increment

UX-016 push CI run 47055773089 at b538b169251e4a18da83990f522e172128666b3f succeeded. FUNC-006 partial source remediation: 76eeb0e2b1d9659e33e7d83fb19ffce632caffde, regression fixtures db89730ca762e990e92af5c1fb78a2a5ab298549, candidate matrix 944765f7b68606fb646c856ba47c38921beb028c. PID start time and set drift, FD identity recheck are diagnostic only. Same-inode FD reopen, transient PID churn, full target identity drift and multi-target traversal remain unresolved. Verify exact current CI; no field acceptance or apply authorization. Next WP1 increment: shared multi-target scan with per-target compatibility and isolated fixtures; avoid weakening existing executor checks.

CI failure investigation: run 47058043159 (db89730...) executed 141 tests with 2 failures, both existing fake proc fixtures missing newly read stat files. Added stable stat fixtures in 79b6f8f88bd3fc8f50297ef4419ffabe7283ea4a and 7cad33259ef0edb812248f639544b8584bcb469a; retained original error-count and completeness assertions. Exact-SHA CI recheck required before next increment.

## WP1-02 shared PID traversal (source increment)

Exact previous HEAD ce96c04b03f3a4d64c969a263b08371c7bc73b84 CI 47058255801 SUCCESS. Shared identity scan fe3abe058b4c10e694f860b9394b3a3e0155aabf, namespace batch 77ffe9fbcd35cb65d104438203df698aa858f597, Wizard integration ca41b4f33ff9074a8c12d457ffe8ef45a088c1d5, regression tests 53149ff971c2bb33d8f182e42e1b47a6fd331b54; exact test commit CI 47058697242 SUCCESS. Matrix update 891b5cb881e6c641d4051d6640a8c26e27ccde10. Multi-target maps/FD scan is shared; LSOF stays per target and namespace/Docker sampling separate. Errors are shared, not independent per-target events. Report duplication and per-target LSOF timeout scaling remain limitations. No global writer proof or destructive scope change. Field NOT_RUN. Next WP1-04 deleted-open FD evidence and WP1-05 scope/namespace correlation; reconcile coverage and summaries before requesting field retest.

## WP1-04/05/06 incremental source review

Prior HEAD ac3082d162178898c180be3f576f2c46d68e0c2c CI 47058897686 SUCCESS. Selected FD unlink evidence 30f0efdeaab7a3a3f8f2a66b63f98dfaceb9e44c; namespace lifetime/NSpid 3b79916e88c78e52b5f4211eaea2323fe94bfb86; preview coverage 41ba915530e426b0e5a86324031c084342eeb08c; tests de4780a623c1412f868c054982d8f2488c70aa7d; matrix 80ff637876bcc4b6d491c9d3f25dc739215d283c. CI 47063410622 ran 148 tests, one legacy namespace fixture failed; deterministic PID order fixed in 46899ba46b4003ac2bc2c849c999c09c94ec1d02 and fixture now explicitly supplies stat/NSpid and one missing mount link in bcde309a7340436988b50ce2e12179b1ab69b2a1, preserving original assertions. Recheck exact CI. Selected identity unlink detection does not inventory previously deleted files. Namespace mountinfo/cgroup/backing-path correlations, shared error aggregation and report scaling remain open. No field acceptance or execution authorization. Next: mountinfo/FD mount ID correlation and privacy-aware coverage summaries; no version bump.

## WP1-05 mount correlation increment

Prior HEAD b3f061445bedae50a856cb2f10481ee63a8f5290 CI 47063570525 SUCCESS. FD mount ID and stable PID attribution 87a01b1b34ee6e5c645e5856dff7ae0eb6f00a28, mountinfo correlation 1576007758aa896c3230b6192177999a61086166, tests 289dfcb6436421a563cb809fc5648fd1987c9055 (push CI 47217595132 SUCCESS), matrix 0a7d546be55692391ed43b49ef5f2400d953f89e. Mount ID/device/PID lifetime/namespace correlation is observational only; cached snapshots, mount reuse, same-inode reopen and actual host backing path remain unresolved. Next: cgroup/exact Docker attribution and shared error accounting, then bound report size and retest affected Wizard menus. No field acceptance or cleanup authorization, no version bump.


### WP1-A runtime ownership candidate observation (2026-12-04)

- FUNC-002/018/020/022/023: exact 64-character Docker ID and independent MainPID/cgroup candidate bases (1f71d969, ea07c25c); process lifetime and namespace snapshots (6aeecb0a, ba3ac363); candidate-only container reinspection and daemon drift (ebac104c, 70a0538f); systemd MainPID/ControlGroup candidates and scope cache (1dbf65e0, 44ef55b1); PID identity stability and malformed input regression (1bfb5765, 9b6f55c9).
- Exact source/test HEAD 9b6f55c92ac9c14816ee027cd1d3c99303f80cde push CI 47244666008 SUCCESS. Field NOT_RUN; no local DGX execution. Source increment complete, ownership/evidence acceptance PARTIAL; E-02/E-03/E-07 remain open. Separate observations do not exclude same-PID restart, transient drift, missed services or remote daemon PID scope mismatch. WP2 owns further startup provenance and ownership validation. No global writer fence or authorization changes; v0.9.6 FEATURE_FREEZE remains.
- Next WP1-B: aggregate shared scan errors once, separate target-specific failures, report explicit coverage denominators; preserve existing schema/consumers. WP1-C handles duplication and LSOF budget.


### WP1-B shared observation coverage (2026-12-04)

- FUNC-003/005/006/007/022, UX-002/015: shared PID coverage/error counts and unique identity match totals 250e4a37; separate namespace and distinct-path coverage 4abb9569; Wizard coverage and fresh blocker omissions 5699c2c6; five regression functions f19851d5. Exact test HEAD f19851d57cf655d1e42da7ec20886851d3894fe9 push CI 47248715316 SUCCESS. Field NOT_RUN.
- Shared scan errors are counted once; per-target legacy mappings still repeat shared data. Alias match counts are not independent usage or reclaim evidence. PID and namespace coverage refer to separate samples; ordinary and elevated observations are not identical PID sets. No evidence gate or authorization upgraded. WP1-B basic source increment complete; WP1-C must preserve existing report consumers and bound LSOF cost. v0.9.6 FEATURE_FREEZE remains.


### WP1-C LSOF budget and target status — handoff checkpoint (2026-12-05)

- FUNC-003/005/022 and UX-002, subject to existing matrix definitions: source commit `c1b436398fac9424f7617fb4fe3a6a8324a4a0a2` adds per-target timeout 60 s, batch budget 120 s, monotonic deadline, explicit TIMEOUT/NOT_RUN and coverage counters. Push CI 47276521679 SUCCESS.
- Source commit `866822dee6c778b58e391bdeac9e3c54a976fd02` adds observation_status() for single and multi-target observations: positive maps/FD/LSOF evidence wins; otherwise incomplete LSOF produces UNVERIFIED, not NOT_OBSERVED. Exact source push CI 47479655164 completed SUCCESS. Individual test logs not independently inspected; dedicated WP1-C regression suite remains pending.
- Budget is an initial policy choice, not measured DGX performance. The elapsed phase includes per-target post-processing; the 120 s deadline does not bound the whole scan, Docker/namespace collection, serialization or subprocess termination. Existing elevated timeout is 300 s. Field NOT_RUN.
- Next session priority: (1) inspect latest HEAD and CI workflow/logs; (2) mock-clock/subprocess tests for capped remaining budget, exhaustion, timeout, skipped observations, positive evidence precedence, target drift, partial stdout, invalid budgets, selection order and Field Evidence classification; (3) review all report consumers and implement strict compact report round-trip, preferably at the persistence boundary if compatible; (4) verify 61-target fixture serialized byte counts, legacy compatibility, nested ordinary/privileged isolation, missing/corrupt reference rejection, checksum-before-resolution and unchanged intent digest semantics; (5) exact-SHA CI and documentation; (6) WP1-D integration and affected-menu read-only field retest preparation.
- Do not remove legacy mapping.errors or namespaces.errors without a validated compatibility resolver. Missing evidence must not become zero errors or a negative observation. No automatic rewriting of old reports; preserve 0600 permissions, SHA256 sidecars, and scope separation. Compact format is NOT_IMPLEMENTED.
- GitHub direct source/document commits on fix/v096-field-review are authorized by the operator. Preserve external changes; no force push, history rewrite, main merge or release. Continue v0.9.6 FEATURE_FREEZE / SOURCE_ONLY. No raw private reports in Git. Fresh explicit OBSERVE consent is required for privileged field observation.
- Final checkpoint: WP1-A/B basic source increments CI SUCCESS; WP1-C PARTIAL; WP1-D pending; WP2–WP6 pending. overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN. No hardware acceptance or evidence gate upgrade.


### WP1-C-1 LSOF regression acceptance (2026-12-05)

- Source `21800f383a0fbec5d4e67de0143aa920fe23d327`: finite nonnegative batch budget validated before observation; cap 120 s, target cap 60 s; timeout preserves complete PID lines and partial stdout/stderr, excludes truncated final PID; iterator selection retained.
- Regression `abf46644849bd7299acb59471bbcfd979147e8ca`: CI 47481786032 SUCCESS, actual logs 173 tests OK (10 dedicated). Follow-up `f610f6435d5f869e717c5c5a451b16c5af813ac3`: CI 47485254697 SUCCESS, Job 145565298090 actual logs 176 tests OK (13 dedicated), including duplicate path denominator, ordinary/privileged independence and missing/drifted field scope. WP1-C-1 SOURCE_CI_PASS; field NOT_RUN.
- Scope: FUNC-003/005/022 and UX-002 only; existing Candidate IDs and E-01–E-10 unchanged. No global writer claim. The deadline bounds LSOF invocation budgets, not total observation runtime.
- Next WP1-C-2: inspect all Wizard tests and report persistence/consumers (02/09/14/15/16–18/V/L, standalone CLI, nested ordinary/privileged); fix compatibility contract before WP1-C-3 compact resolver. WP1-C overall PARTIAL; WP1-D and WP2–WP6 pending. v0.9.6 FEATURE_FREEZE / SOURCE_ONLY; overall NOT_CERTIFIED, authorization BLOCKED, execution_plan false, global_writer_fence UNVERIFIED, production_release BLOCKED, user_cleanup NOT_RUN.


### WP1-C-2 compatibility review (2026-12-05)

- Reviewed 73 existing Wizard/Field/acceptance test methods and production JSON consumer paths, including shell baseline workflows. Design contract: [WP1C-COMPACT-REPORT-CONTRACT.md](WP1C-COMPACT-REPORT-CONTRACT.md), commit `c68237b773faf175151baf7ffec2b38d67453324`.
- WP1-C-2 DESIGN_REVIEW_COMPLETE; WP1-C-3 implementation pending. Restrict codec to Wizard observation report persistence, verify checksum before resolving, preserve legacy and logical digest, isolate ordinary/privileged scopes. Generic execution-plan and backup readers unchanged. CI for design documentation to be checked separately.
- No DGX field acceptance or change to existing Candidate IDs/E-01–E-10. WP1-C PARTIAL; existing safety contract unchanged.


### WP1-C source acceptance (2026-12-05)

- Compact codec `9c862167b1af0bcd92182885e1d97423455bbefb`, Wizard persistence boundary `6f11b97f7be34c9a9ce995dc4bfab29ddc97b9b1`, core tests `754266511816b8b4bf3de2395ab8df168e37ec74`: CI 47506021103 SUCCESS, 183 tests OK (7 compact).
- Alias normalization, numeric reference ID and encoder self-round-trip `e22ef80b7fcd28a2b6f7da4e207ac6eb4378e7df`; integration tests `72808ec3bdab6b4ad494e89fe5c7506c14f8c65f`: exact-SHA CI 47506246694 SUCCESS, actual job 145631078791 logs 187 tests OK (11 compact, 13 LSOF retained). Menu V legacy/compact logical compare, 09-to-16 fresh paths, 14/15 evidence ordinary/privileged and alias round-trip tested with mocked observations. Generic rp.save/load/digest, executable plans, backups, CLI and engine unchanged.
- Synthetic 61 targets per ordinary/privileged scope with 80 PID entries: actual serialized legacy 6,337,373 bytes; compact 261,478 bytes (95.87% smaller). Round-trip, logical digest, summary, hash-first, sidecar, 0600, missing/null/empty distinction and negative references covered. No real report size, total scan latency, peak memory or hardware claim. External consumers of compact raw JSON require compatible decoding; legacy files are not rewritten.
- WP1-C SOURCE_CI_PASS within planned synthetic scope; WP1-D integration and field reacceptance preparation next. Preserve all Candidate IDs and E-01–E-10. No actual DGX observation or cleanup. v0.9.6 FEATURE_FREEZE / SOURCE_ONLY; overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN. Documentation HEAD CI separate from source acceptance.

### WP1-D integrated regression checkpoint (2026-12-05)
- Test-only commits `07b44e1c48d742622154e55b063557d03033d9fe` and `171184aed55098cf37e3c70afa47f65fa8602e31`. Exact latest test SHA push CI 47515595974 SUCCESS, Job 145660319538 actual logs: 192 tests OK (5 dedicated WP1-D methods), shell syntax, dry-run and CLI entry checks succeeded. Previous 187 regressions retained. WP1C_BYTES legacy=6337373 compact=261478 unchanged synthetic fixture.
- `tests/test_wp1d_integration.py` connects 61 temporary-file paths / 60 identities, synthetic proc, actual shared scanner and namespace observation, deterministic mocked LSOF and Docker boundaries, independent ordinary/elevated fixture scopes, field packet and compact persistence. Compound permission, vanished FD, PID start-time change, file identity drift, timeout and skipped LSOF; corrupt checksum and missing reference rejected at menu 16 boundary; incomplete legacy paths trigger fresh review and failed privileged observation remains unverified. Menus 17/18 review current inventory (mocked in fixture), do not reuse menu09 observations or automatically elevate; report remains BLOCKED, execution_plan false. No production source changed.
- Planned T01–T05 synthetic scenarios PASS; not exhaustive proof of Candidate acceptance, actual global writer absence, or field behavior. Full 40-Candidate / E-01–E-10 evidence ledger and field reacceptance procedure remain pending. WP1-D IN_PROGRESS; next D-01–03 evidence mapping and D-08–10 documentation, targeted additional tests only if specific uncovered acceptance condition warrants them.
- v0.9.6 FEATURE_FREEZE / SOURCE_ONLY; overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN; field NOT_RUN. No actual DGX operations, automatic sudo, cleanup, release or main merge. Documentation HEAD CI must be checked separately.

### WP1-D documentation preparation (2026-12-06)
- Previous documentation SHA 36b301d758ce33385f7e75ac86ff3074f1bc81ad push CI 47515700921 SUCCESS, job 145660642567 actual logs 192 tests OK (5 WP1-D), 4.551 s.
- [WP1-INTEGRATION-ACCEPTANCE.md](WP1-INTEGRATION-ACCEPTANCE.md), commit 7a8b8ae8bf2b2844adef501e4d95d6ce3888e61a: 40 Candidate IDs and ten gates mapped to representative source/test evidence, with gaps preserved. [WP1-FIELD-REACCEPTANCE.md](WP1-FIELD-REACCEPTANCE.md), commit da26658f0c7c98018e9d048bc41bf01a4cd0fd3b: operator-driven Wizard sequence, integrity/coverage/identity and performance measurement, safety and stop rules. Field NOT_RUN.
- D-01–03 traceability prepared; D-04–07 planned synthetic scenarios PASS; D-08–09 procedure prepared; D-10 final documentation cross-check and exact final HEAD CI pending. WP1-D remains IN_PROGRESS until that check; no blanket Candidate acceptance. No production source changes. v0.9.6 FEATURE_FREEZE / SOURCE_ONLY, E-01–E-10 OPEN; overall NOT_CERTIFIED, authorization BLOCKED, execution_plan false, global_writer_fence UNVERIFIED, production_release BLOCKED, user_cleanup NOT_RUN. Next: review exact final HEAD and CI logs, then operator-driven field reacceptance; WP2–WP6 remain pending.

### WP1-D source integration closure (2026-12-06)
- Documentation baseline 899f9c0f4fa803aa00122af5548ff6ddbe7ae731, exact push CI 47535430416 SUCCESS, job 145721661501 actual logs: 192 tests OK (5 WP1-D), 2.927 s; shell syntax, dry-run, Wizard/Manager and CLI entry checks passed. Synthetic compact bytes unchanged (6337373 -> 261478).
- Compared source/test SHA 171184aed55098cf37e3c70afa47f65fa8602e31 with validated documentation baseline: six documentation-only commits, five files, no source/test changes. Cross-checked integration ledger, field procedure, Candidate Matrix, DGX Acceptance and handoff. All 40 unique defined Candidate IDs retained (15 WP1_CI, 7 RELATED_CI, 17 PARTIAL, 1 DEFERRED); all ten evidence gates OPEN. F01–F13 procedure prepared.
- WP1-A/B/C/D SOURCE_CI_PASS within planned source/synthetic scope; D-01–D-03 traceability complete, D-04–D-07 planned regression complete, D-08–D-09 prepared, D-10 closure recorded against the validated documentation baseline. This closure note is a new documentation-only commit: verify its exact push CI separately. No blanket acceptance of all Candidate conditions; field NOT_RUN, including actual report size, timings, RSS and global scope. No further WP1 expansion without specific reproducible defect or missing acceptance evidence.
- Next operator task: follow WP1-FIELD-REACCEPTANCE.md starting F01/F02, collect sanitized counts and integrity evidence, then F03 and remaining applicable read-only steps. WP2–WP6 PENDING; decide subsequent order from field results. No actual DGX observation by assistant, automatic sudo, service change, cleanup, release or main merge.
- v0.9.6 FEATURE_FREEZE / SOURCE_ONLY. overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN.

### Next session entry — DGX Git pull and field reacceptance (2026-12-06)

- Closure-record SHA `fdd209a806a0fe3f9db4660c1b6499e6d2dfb976` independently verified: push CI 47540614720 SUCCESS, Job 145737818131 actual logs 192/192 OK (5 WP1-D), 3.281 s, synthetic compact bytes unchanged, dry-run no cleanup. Branch matched exactly before this documentation update.
- WP1-A/B/C/D SOURCE_CI_PASS within planned scope; field NOT_RUN. The latest branch HEAD must be rechecked by the next session, including exact push CI and actual logs for any newer documentation commit. Do not mistake the prior validated SHA for the newest branch tip. No new production code in this handoff.
- First operator step is explicit Git synchronization on the existing DGX checkout, not a fresh installation or a cleanup. Check `git remote -v` locally (redact credential-bearing URLs before sharing), `git branch --show-current`, `git rev-parse HEAD`, `git status --short`. Confirm the intended origin repository and branch fix/v096-field-review. Preserve local reports, backups, sessions and untracked files. If wrong branch, tracked changes, conflicting untracked files, ahead/diverged history or unexpected remote changes, stop and review; no reset, stash, checkout, clean, force or rebase automatically.
- After confirming trusted remote, expected clean tracked checkout and fast-forward-only history, operator runs `git pull --ff-only origin fix/v096-field-review`. Recheck HEAD, status and remote CI; no sudo. This is an explicit operator action, not automatic pull by Wizard. If pre-pull check is ambiguous, use `git fetch origin fix/v096-field-review` and `git rev-list --left-right --count HEAD...FETCH_HEAD` to establish divergence; no automatic merge resolution.
- Then follow [WP1-FIELD-REACCEPTANCE.md](WP1-FIELD-REACCEPTANCE.md): ordinary-user `python3 wizard.py`, F01 menu10 intended roots, F02 menu09 two exact files, optional fresh explicit OBSERVE only after trusted-checkout review, then compare sanitized results before F03 61-target run. Preserve actual counts and all target identities locally; prior 61 selection and previous field results are historical, not mandatory outcomes. F04–F13 subsequently as applicable. Do not run whole Wizard as root.
- Next-session assistant must inspect GitHub and permanent documents, provide operator commands in small stages, analyze actual returned evidence, record PASS/FAIL/UNVERIFIED/NOT_RUN by step and scope, and commit only sanitized summaries or justified minimal source/test changes on the authorized branch; exact-SHA CI required. Never invent actual device results or commit raw reports/logs/backups/private identities. WP2–WP6 PENDING until field evidence informs priority.
- All existing 40 Candidate definitions and E-01–E-10 retained; gates OPEN. FEATURE_FREEZE / SOURCE_ONLY, v0.9.6, overall NOT_CERTIFIED, authorization BLOCKED, execution_plan false, global_writer_fence UNVERIFIED, production_release BLOCKED, user_cleanup NOT_RUN. No automatic sudo, service restart, data deletion, release, version bump or main merge.
