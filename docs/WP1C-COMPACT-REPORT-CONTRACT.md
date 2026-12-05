# WP1-C-2 — Compact evidence compatibility contract (v0.9.6)

Status: DESIGN / SOURCE_ONLY. Baseline ec956d9c93b6adaee475f13654a14ba7c6f5ee51, push CI 47486283544 SUCCESS. WP1-C-1 source acceptance is unchanged. No field acceptance.

## Consumer audit

Inspected production Python JSON persistence/consumer call sites, shell preflight/postflight, and assertions in test_wizard (9), test_wizard_evidence (21), test_wizard_gate_review (14), test_wizard_menu_flow (3), test_field_evidence (12), test_field_review (9), test_acceptance (5): 73 existing test methods, included in the 176-test suite. The earlier 13 dedicated LSOF tests and shared observation tests remain mandatory regression coverage.

| Surface | Existing contract | Compact treatment |
|---|---|---|
| 09 ordinary/privileged | Full target report; separate consent and child UID/path validation | Compact only saved batch evidence; child stdout unchanged |
| 14/15 evidence | field.collect uses full ordinary/privileged data; exact identity, intent digest, BLOCKED | Independent nested observation scopes; target_reviews, intent and digest unchanged |
| 16–18 | mode report; previous_targets reuses only paths, fresh observation; optional explicit privilege | Independent target_observations and privileged_target_observations |
| 02 comparison | acceptance.runner.compare on baseline documents | Baseline unchanged; no compact baseline |
| 10 -> 09 | storage roots/candidates loaded via ev.load_report | Storage report unchanged |
| V compare | equality and rp.digest on decoded documents; raw file hash separate | Restore before comparison; compact/legacy logical equality |
| V plan / 14/15 intent | planner/intent validation; no executable discard | Intent and image plans unchanged |
| L | directory listing, not JSON decoding | No change; sidecar remains |
| CLI wizard gate/execute, backup/data_backup, recovery/restore_evidence, reset_plan | rp.load of plans, manifests, trial documents, baseline/space reports | No generic resolver or compact writes |
| namespace CLI / wizard namespace-observe | rp.save or full stdout, elevated child parses json.loads | No change |
| shell audit, preflight, postflight | text audit; acceptance baseline/compare via CLI | No change |
| journal/session, quarantine/cache/file reports, policy config | independent JSON/JSONL, rp.save/load | No change |

Key source: core/workbench.py:116–165, 180–365; core/wizard_evidence.py:23–136, 303–325, 557–580; core/field_evidence.py; analyzers/ple_analyzer.py:76–125; reset_plan.py:17–18,46–52; wizard.py; acceptance/runner.py; core/engine.py; core/restore_evidence.py; backup and recovery modules.

## Codec contract for WP1-C-3

- At Wizard save_report/load_report only, use an explicitly versioned compact evidence envelope. Legacy reports stay readable and are never rewritten. Non-observation documents (plans, intents, baselines, storage, config, manifests) keep their existing format. Restrict candidate scope to root namespace batch or known nested observation keys (ordinary, privileged, target_observations, privileged_target_observations); no recursive generic dedup across arbitrary documents.
- Only exact repeated values in existing evidence fields may be shared. Candidate fields: namespaces (including errors), containers, mapping.errors, mapping.pid_observations, mapping.pid_set_before/after, mapping.pids_added/removed where present. Preserve per-target identities, matches, fd_matches, PSS, LSOF, errors and status. Never infer equality from field name or identity alone. Absent keys and explicit null/empty values remain distinguishable.
- References scoped to one observation batch and field type, not globally interned across ordinary/privileged. No external reference or filesystem access. Unknown version, malformed reference, duplicate or missing key, orphan shared data, wrong scope/field/type, inconsistent logical digest must raise ValueError, not substitute empty evidence. Resolve to independent mutable objects.
- Verify raw saved bytes against existing SHA256 sidecar before JSON interpretation or resolver. Preserve LOCAL_HASH_MATCH / NO_RECORDED_HASH for legacy. New compact documents require their sidecar; local hash and logical digest detect corruption, not authenticity. Preserve exclusive 0600 report and sidecar and non-overwrite semantics.
- Logical digest is rp.digest(full_document); compare before/after round trip and preserve existing intent digest semantics. Full report summaries and opt-in display remain unchanged. Use compact only when serialized bytes are smaller; no claims about memory savings or real DGX performance.
- Generic rp.save/load/digest and execution engine unchanged. No operational apply, auto sudo, protection relaxation or field status upgrade.

## Acceptance

61-target synthetic fixture with repeated PID/namespace/Docker/errors, ordinary and privileged scopes with overlapping PID values but different evidence; exact round-trip, size in actual serialized bytes, full summary equality, logical digest equality, legacy/no-sidecar behavior, 0600 and exclusive write. Test missing/invalid/foreign references, wrong version, missing evidence, modified shared data, raw checksum mismatch before decode, nested scope isolation, no default empty evidence. Exercise previous_targets fresh path reuse, V logical compare, Field Evidence status preservation, unchanged image plan/intent/CLI behavior. Existing tests remain required. Exact-SHA CI and actual logs before SOURCE_CI_PASS. No real raw reports in Git.

WP1-C remains PARTIAL; WP1-D integration pending; E-01–E-10 and all Candidate IDs unchanged. overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN.


### WP1-C source acceptance (2026-12-05)

- Compact codec `9c862167b1af0bcd92182885e1d97423455bbefb`, Wizard persistence boundary `6f11b97f7be34c9a9ce995dc4bfab29ddc97b9b1`, core tests `754266511816b8b4bf3de2395ab8df168e37ec74`: CI 47506021103 SUCCESS, 183 tests OK (7 compact).
- Alias normalization, numeric reference ID and encoder self-round-trip `e22ef80b7fcd28a2b6f7da4e207ac6eb4378e7df`; integration tests `72808ec3bdab6b4ad494e89fe5c7506c14f8c65f`: exact-SHA CI 47506246694 SUCCESS, actual job 145631078791 logs 187 tests OK (11 compact, 13 LSOF retained). Menu V legacy/compact logical compare, 09-to-16 fresh paths, 14/15 evidence ordinary/privileged and alias round-trip tested with mocked observations. Generic rp.save/load/digest, executable plans, backups, CLI and engine unchanged.
- Synthetic 61 targets per ordinary/privileged scope with 80 PID entries: actual serialized legacy 6,337,373 bytes; compact 261,478 bytes (95.87% smaller). Round-trip, logical digest, summary, hash-first, sidecar, 0600, missing/null/empty distinction and negative references covered. No real report size, total scan latency, peak memory or hardware claim. External consumers of compact raw JSON require compatible decoding; legacy files are not rewritten.
- WP1-C SOURCE_CI_PASS within planned synthetic scope; WP1-D integration and field reacceptance preparation next. Preserve all Candidate IDs and E-01–E-10. No actual DGX observation or cleanup. v0.9.6 FEATURE_FREEZE / SOURCE_ONLY; overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN. Documentation HEAD CI separate from source acceptance.
