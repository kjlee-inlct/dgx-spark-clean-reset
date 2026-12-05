# WP1-D integration acceptance ledger — v0.9.6

Status: SOURCE_ONLY / FEATURE_FREEZE. Field acceptance NOT_RUN. Existing definitions in [WIZARD-CANDIDATE-MATRIX.md](WIZARD-CANDIDATE-MATRIX.md) are authoritative; this ledger does not redefine or close any ID.

## Exact evidence baseline

- Production/test SHA 171184aed55098cf37e3c70afa47f65fa8602e31; push CI 47515595974, job 145660319538: 192/192 OK, five WP1-D tests, 4.530 s.
- Prior handoff SHA 36b301d758ce33385f7e75ac86ff3074f1bc81ad; push CI 47515700921, job 145660642567: actual logs 192/192 OK, 4.551 s. All original 187 retained.
- WP1-A/B/C cumulative implementation and exact historical commits are recorded in SESSION-HANDOFF.md and WIZARD-CANDIDATE-MATRIX.md. WP1-D changes tests/documentation only; no production changes.
- Synthetic compact fixture: 6,337,373 -> 261,478 bytes (95.87% smaller), not a field or memory result.

## D-01–03: Candidate traceability

Abbreviations: ev=core/wizard_evidence.py; ns=analyzers/namespace_analyzer.py; ple=analyzers/ple_analyzer.py; field=core/field_evidence.py; workbench=core/workbench.py. Other modules are named by source stem. Test references use tests/test_<stem>.py::test_<method>. All named tests passed at the exact baseline; references are representative assertions, not blanket acceptance. WP1_CI means relevant WP1 synthetic assertions pass; RELATED_CI means existing related assertions pass; PARTIAL means incomplete direct coverage; DEFERRED retains original deferral. All rows require applicable field review (NOT_RUN on latest SHA), not all require WP1 new tests. Non-WP1 gaps remain in original matrix / WP2–WP6 backlog; do not invent work-package ownership where undefined.

| ID | Implementation boundary | CI test evidence | Source evidence | Remaining condition / field blocker |
|---|---|---|---|---|
| UX-001 | workbench.menu | wizard_evidence:single_digit | PARTIAL | 01 and invalid dispatch equivalence |
| UX-002 | ev.summarize; workbench.report | shared_observation:preview_coverage_counts_all_61, summary_exposes_coverage_and_blocker_omissions | WP1_CI | all affected menu summaries on device |
| UX-003 | ev.save_report/load_report | wizard_evidence:report_exclusive; compact_report:hash_before_decode_and_required_sidecar; wp1d_integration:invalid_compact_report_rejected_at_menu_boundary | WP1_CI | concurrent saves and failed-save messaging not fully exercised |
| UX-004 | workbench.pick_docker/row_label | wizard:selected_dependency (indirect only) | PARTIAL | similar names and immutable ID selection |
| UX-005 | workbench.row_label/image_plan | none directly mapped | DEFERRED | all tags and immutable digest display |
| UX-006 | ev.choose; workbench.ask_choice/ask_path | wizard_evidence:selection_retry, single_cancel_and_multi_selection | PARTIAL | all free-text paths and no mutation |
| UX-007 | workbench.pick_backup; ev.backup_review | wizard_gate_review:b_menu_report | PARTIAL | real manifests and wrong-root selection |
| UX-008 | ev.intent_review; workbench.plan_review | wizard_gate_review:intent_blockers, discard_not_executable | PARTIAL | all blocker paths and recovery prerequisites |
| UX-009 | ev.manual_backup_review/backup_review | wizard_gate_review:manual_checksum_not_recovery | PARTIAL | independent restore E-09 |
| UX-010 | workbench.menu/module | none directly mapped | PARTIAL | reproduce duplicate child BLOCKED |
| UX-011 | workbench.pick_docker; ev.docker_review | wizard_gate_review:network_blockers_distinct (policy only) | PARTIAL | exact network ID and selection |
| UX-012 | recovery/docker_recreate.py:network_contract | wizard_gate_review:network_blockers_distinct | RELATED_CI | real default/attached network |
| UX-013 | ev.storage_report; workbench.dispatch 09/10; field.collect | wizard_menu_flow:storage_to_namespace_flow; field_evidence:stale_selection_blocked | WP1_CI | real roots and stale paths |
| UX-014 | ev.choose/target_report; ns.observe_many | wizard_evidence:single_cancel_and_multi_selection; wp1c_lsof_budget:duplicate_selection_coverage; wp1d_integration:61_targets_observation_to_persistence_and_field | WP1_CI | real 61 paths and exact identity |
| UX-015 | ev.elevated_target_report; workbench.dispatch | wizard_gate_review:elevated_fixed_observe_only; wp1d_integration:legacy_paths_only_and_failed_privileged_review | WP1_CI | real UID/consent and coverage |
| UX-016 | ev.choose | wizard_evidence:single_selection_contract, single_cancel_and_multi_selection | RELATED_CI | field selector behavior |
| UX-017 | ev.mode_report; workbench.review/dispatch | compact_report:menu_16_fresh_scope_from_compact_09; wp1d_integration:keep_and_full_review_no_observation_reuse_or_apply | WP1_CI | real counts and summary parity |
| FUNC-001 | ev.intent_review; workbench.plan_review | wizard_gate_review:discard_not_executable; wizard_menu_flow:intent_to_gate_review | PARTIAL | distinct disposal approval; no new apply |
| FUNC-002 | ev.additive_policy/host_dependencies; core policy | wizard_gate_review:protection_provenance_no_secret, additive_policy, mount_overlap; wizard_menu_flow:fake_docker_protected_dependencies | WP1_CI | qwen38-flash conflict, actual provenance E-07 |
| FUNC-003 | ple.scan_many; ns.observe_many; field.target_result | wp1d_integration:61_targets_observation_to_persistence_and_field, compound_identity_and_proc_failures | WP1_CI | E-01–05 global scope remains unknown |
| FUNC-004 | ev.backup_review/manual_backup_review; workbench.plan_review | wizard_gate_review:manual_checksum_not_recovery; wizard:backup_required | PARTIAL | E-09 real backup/restore |
| FUNC-005 | ple.scan_many/_scan; ns.observe_many | shared_observation:shared_errors_count_once_for_61_paths, shared_final_pid_scope_unknown_and_changed; wp1d_integration:compound_identity_and_proc_failures | WP1_CI | actual denominators; malformed proc combinations not exhaustive |
| FUNC-006 | ple.pid_start_time/_scan; ns.observe_many | field_evidence:pid_reuse_is_not_clean_absence, pid_set_drift; wp1d_integration:compound_identity_and_proc_failures | WP1_CI | transient churn/same-inode reopen; real races |
| FUNC-007 | ns.namespaces/observe_many | shared_observation:namespace_partial_and_stable_counts; wizard_gate_review:scan_coverage_not_complete | WP1_CI | external namespace not observed; no global proof |
| FUNC-008 | analyzers/storage_discovery.py; ev.storage_report | field_review:hf_blob_and_compile_cache | RELATED_CI | actual extensionless blobs |
| FUNC-009 | ev.root_choices/host_dependencies | wizard_evidence:root_choices_mount_and_missing; wizard_gate_review:mount_overlap | PARTIAL | actual bind source/destination/RW and dependencies |
| FUNC-010 | ev.presence/storage_report; workbench.dispatch 10 | wizard_evidence:missing_optional_not_scanned, invalid_root_not_scanned | RELATED_CI | actual optional roots; source status MISSING |
| FUNC-011 | ple.candidate_name/is_candidate | field_review:mapping_false_positive_and_true_candidate | RELATED_CI | actual naming and unknown classification |
| FUNC-012 | analyzers/storage_discovery.py | field_review:hf_blob_and_compile_cache | RELATED_CI | actual compile-cache structure |
| FUNC-013 | cleanup/cache_cleanup.py; host policy | field_review:cache_discovery_not_allowlist, unsupported_apply_still_blocked (related) | PARTIAL | planner/engine exact HF rejection not independently mapped |
| FUNC-014 | ev.tree_evidence/allocation_summary; ple.scan_many | wizard_gate_review:cross_root_dedup; wizard_evidence:tree_links_and_git; shared_observation:alias_unique_match_and_invalid_coverage | WP1_CI | E-06/E-10 actual links and reclaim |
| FUNC-015 | analyzers/conda_discovery.py | field_review:conda_absent, conda_permission_error_not_hidden | PARTIAL | timeout/malformed distinctions |
| FUNC-016 | ev.venv_report; workbench.dispatch 12 | wizard_evidence:menu12_independent_python | PARTIAL | bounded actual roots and coverage |
| FUNC-017 | ev.runtime_report/service_details_report | field_evidence:service_properties; wizard_evidence:service_candidate_evidence | PARTIAL | all unit states and ownership |
| FUNC-018 | ev.process_links/process_identity/recheck_runtime_containers/recheck_runtime_services | wizard_evidence:runtime_container_recheck, process_links_ambiguous_candidates_not_attested, service_recheck_scope_cache, process_identity_stability | WP1_CI | startup provenance and atomic ownership; WP2 follow-up |
| FUNC-019 | ev.intent_review; field.collect | wizard_evidence:intent_never_executable; wizard_menu_flow:intent_to_gate_review | RELATED_CI | no unified apply; retain safety |
| FUNC-020 | ev.compare_intent; planner.validate; engine | reset_plan:drift (legacy related); field_evidence:prior_identity_change_visible; wizard_gate_review:intent_blockers | PARTIAL | all daemon/policy/metadata mutation paths |
| FUNC-021 | workbench.image_plan/plan_review; engine | field_review:unsupported_apply_still_blocked; wizard:backup_required | PARTIAL | full existing executor negative matrix |
| FUNC-022 | ev.previous_targets/mode_report; field.collect/target_result | compact_report:menu_field_evidence_roundtrip; wp1d_integration:legacy_paths_only_and_failed_privileged_review, compound_identity_and_proc_failures | WP1_CI | real fresh intent binding and missing scope |
| FUNC-023 | ev.mode_report; workbench.review | wp1d_integration:keep_and_full_review_no_observation_reuse_or_apply; wizard_evidence:keep_mode_network_not_authorized | WP1_CI | model provenance/backup/Writer; apply blocked |
## E-01–E-10 evidence gates (all OPEN)

| Gate | Source support | Synthetic evidence | Actual field / blocker |
|---|---|---|---|
| E-01 | ple.scan_many, ns.observe_many, field.target_result | wp1d_integration:61_targets_observation_to_persistence_and_field, compound_identity_and_proc_failures; wp1c_lsof_budget:status_matrix | NOT_RUN; global writer fence UNVERIFIED |
| E-02 | ns.namespaces, ev.process_identity | shared_observation:namespace_partial_and_stable_counts; wizard_evidence:process_identity_independent_reads | NOT_RUN; external PID scope unknown |
| E-03 | ns.correlate_fd_mounts, parse_mountinfo | shared_observation:mountinfo_scope_and_device_correlation, invalid_mountinfo | NOT_RUN; host backing path unverified |
| E-04 | ple._scan FD link count | shared_observation:deleted_open_fd_matches_original_identity | NOT_RUN; only selected identity, inaccessible FD unknown |
| E-05 | ple._scan, ns.observe_many | wp1d_integration:compound_identity_and_proc_failures; field_evidence:pid_set_drift | NOT_RUN; non-atomic samples, transient churn |
| E-06 | ev.allocation_summary, ple.scan_many | shared_observation:shared_scan_exact_identity_and_hardlinks; wizard_gate_review:cross_root_dedup | NOT_RUN; real HF identity/alias comparison |
| E-07 | ev.host_dependencies, runtime rechecks | wizard_menu_flow:fake_docker_protected_dependencies; wizard_evidence:runtime_container_recheck | NOT_RUN; actual dependency and startup provenance |
| E-08 | ev.root_choices, mode_report, storage discovery | field_review:hf_blob_and_compile_cache; wp1d_integration:keep_and_full_review_no_observation_reuse_or_apply | NOT_RUN; candidate discovery is not full model provenance |
| E-09 | ev.backup_review, manual_backup_review | wizard_gate_review:manual_checksum_not_recovery; wizard:backup_required | NOT_RUN; independently accepted backup/restore |
| E-10 | ev.tree_evidence/allocation_summary | wizard_gate_review:cross_root_dedup; v096:real_temp_unlink (temporary fixture only) | NOT_RUN; authorized isolated physical delta required |

## D-04–07 integrated regression result

T01–T05: SOURCE_CI_PASS within the five planned synthetic methods in tests/test_wp1d_integration.py. 61 paths / 60 identities, shared scanner, namespace, mock LSOF/Docker, field packet, persistence, compound failures, menu16 corrupt/legacy consumers and 17/18 review-only all passed. Menus 17/18 use fresh inventory, not menu09 target re-observation. Menu V logical compare covered by test_compact_report; L lists local artifacts rather than decoding reports. Actual menu09/10/13/14/15/16–18/V/L behavior remains field pending. D-06 synthetic safety scope only, not exhaustive UX acceptance. No new source defect confirmed by these fixtures. Additional tests require specific reproducible gaps, not unlimited expansion.

## D-08–10 and exit rule

Follow WP1-FIELD-REACCEPTANCE.md when available. Source integration may be closed only after procedure and documentation consistency review and exact documentation HEAD CI; hardware remains NOT_RUN. No automatic sudo, cleanup, service change, allowlist expansion, version bump, main merge or release. overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN.
