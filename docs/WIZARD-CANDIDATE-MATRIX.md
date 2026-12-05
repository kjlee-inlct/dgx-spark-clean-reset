# Wizard v0.9.6 field candidate matrix — latest review
IDs retained, all are Wizard requirements. SOURCE means implemented in source, field verification pending. PARTIAL means a review/diagnostic feature exists but the original end-to-end requirement remains unresolved. EVIDENCE means real-device facts necessary; do not bypass protection. Prior field menu runs 18/18 are not new-version acceptance. B/R/Q/S/V/L real tests NOT_RUN. Existing destructive contracts unchanged.

| ID | Current Wizard source capability | Status / field acceptance |
|---|---|---|
| UX-001 | 1/01 normalization, invalid menu retry | SOURCE: enter both |
| UX-002 | summaries, optional full JSON | SOURCE: check 01/09/10/13/14 |
| UX-003 | exclusive auto report filename and hash sidecar; explicit plan save | SOURCE: check saved file/reopen |
| UX-004 | full identity selected by numbered name list | SOURCE: 04/07 |
| UX-005 | image tags shown | SOURCE: 05 |
| UX-006 | menu/choice/number/path retry; blank cancel | SOURCE: invalid input, no command mutation |
| UX-007 | existing backup directories selectable | SOURCE: 06/B/V |
| UX-008 | review gate reasons, recovery/discard contract | SOURCE: missing backup and blocked mode |
| UX-009 | backup existence and independent verification | SOURCE: wrong path/checksum/manifest |
| UX-010 | avoid duplicate child BLOCKED messages | SOURCE: command failure |
| UX-011 | network name/id list | SOURCE: 07 |
| UX-012 | original record: default vs attached network blocker not distinguished; separate reasons | SOURCE: 07 |
| UX-013 | discovered PLE paths from 10 report | SOURCE: 10 then 09 |
| UX-014 | multi-target review, explicit multiple paths | SOURCE: 09 |
| UX-015 | opt-in sudo read-only subprocess, UID/coverage | SOURCE: ordinary + privileged comparison |
| UX-016 | comma/space selections and retry | SOURCE: 05/14/15 |
| UX-017 | mode reports, prerequisites and target evidence | SOURCE: 16–18 |
| FUNC-001 | separate non-executable recovery/discard intent and evidence contract | PARTIAL: actual discard execution policy and approval unresolved |
| FUNC-002 | exact protection provenance, additive policy, inherited dependencies | EVIDENCE: qwen38-flash conflict; no override |
| FUNC-003 | ordinary/privileged target observation | EVIDENCE: real scope and writer proof |
| FUNC-004 | official settings/data/model and manual checksum independently verified | EVIDENCE: actual backup artifacts and recovery coverage |
| FUNC-005 | PID success counters, categorized errors | SOURCE: report completeness remains false |
| FUNC-006 | ENOENT/ESRCH classified possible race, never silently ignored | SOURCE: real race detail pending |
| FUNC-007 | visible scope coverage separate from global certification | SOURCE: complete remains false even at 100% |
| FUNC-008 | structural HF blob candidate discovery | SOURCE: 10 verify two extensionless files |
| FUNC-009 | Docker bind and workspace root provenance | SOURCE: 10 four known roots |
| FUNC-010 | missing optional roots shown, not walked | SOURCE: 10 |
| FUNC-011 | PLE token/suffix instead of substring | SOURCE: 01/10/16–18 |
| FUNC-012 | vLLM compile cache classification | SOURCE: 10 |
| FUNC-013 | HF cache observation-only, existing cache allowlist unchanged | SOURCE: 11 |
| FUNC-014 | inode/path dedup, external hardlink candidates, Git/mount boundaries | PARTIAL: no guaranteed reclaimed bytes; real measurements |
| FUNC-015 | Conda absent distinct from permission/failure | SOURCE: 12 |
| FUNC-016 | independent bounded venv review | SOURCE: 12; not exhaustive environment certification |
| FUNC-017 | expanded protected service name candidates | SOURCE: 13 |
| FUNC-018 | exact PID/cgroup/container/unit and startup name correlation | PARTIAL: ownership/global startup proof not certified |
| FUNC-019 | unified selected Docker/storage/cache intent and ordered review phases | PARTIAL: no unified apply contract |
| FUNC-020 | policy/identity/daemon and fresh metadata review, local hashes | PARTIAL: existing executable image gate retained; no new discard apply |
| FUNC-021 | multiple exact selected resources; existing image apply only | SOURCE for review; actual broader deletion remains gated |
| FUNC-022 | fresh re-observation using paths from menu09 reports, optional privilege | PARTIAL: no stale evidence authorization or global writer fence |
| FUNC-023 | model/image/volume/network preservation explicit | SOURCE for review; keep-models apply blocked |

## Collection order after CPU acceptance
10 (four known roots, do not sum overlapping roots), 09 (two exact large files, ordinary then opt-in elevated), 11, 04/07 and 01 (Docker protection/identity), 12/13, 14/15 (exact intent and protection), 16–18 only affected review. Existing 02 baseline and 05/14/15 plan files can be read by explicit path; compare file hashes/identities using V after collection. B/R/Q/S/V/L as next auxiliary stage. Preserve OpenWebUI/Portainer, all networks/volumes, Git source, OS, swap and development environment. Separate actual approval before any deletion.

## Targeted field evidence integration
Menu 14/15 `evidence` reopens a selected Intent, refreshes Docker/host identity, binds explicitly chosen file observations to exact current device/inode/size/mtime, and records ordinary and optional privileged results, checks and prior intent digest. Menu 09 independently observes lsof, including nonzero return, warnings and FD access flags. Menu 13 offers selected service property review (MainPID, ControlGroup, startup state and unit paths; no environments/commands). Tree reports record per-filesystem free/available bytes; no physical reclaim claim. These changes address collection for remaining FUNC-003/014/018/019/020/022 without expanding execution. FUNC-001 actual discard contract remains separate; FUNC-002/004 need real artifacts and provenance. Do not treat absence as authorization. Real DGX retest still NOT_RUN.

## 2026-12-03 final classification and test acceptance contract

Classification is separate from the existing implementation/evidence status above. The source-status column is retained as historical implementation state. Review class meanings: CONFIRMED_DEFECT = reproduced mismatch/bug; PARTIAL_DEFECT = requirement partly met; EVIDENCE_GAP = proof/coverage missing, not necessarily a code bug; DEFERRED = intentionally postponed; INTENTIONAL_SAFETY = fail-closed behavior that must remain. A row can be SOURCE and still have EVIDENCE_GAP.

| ID | Final review class | Fixed acceptance test (must pass unless explicitly marked evidence-only) |
|---|---|---|
| UX-001 | PARTIAL_DEFECT | Exercise menu input as `1` and `01`; both must dispatch to the same intended menu exactly once. Invalid numeric input must retry without dispatching another action. |
| UX-002 | PARTIAL_DEFECT | For menus 01/09/10/13/14/16–18, compare summary counts with parsed JSON counts; truncated summaries must state shown/total and omitted count. Full JSON remains opt-in. Sensitive fields must not be added to summaries. |
| UX-003 | PARTIAL_DEFECT | Create two reports concurrently with same timestamp granularity; filenames must be exclusive/non-overwriting. Recompute SHA256 sidecar from exact saved bytes; mismatch must refuse reuse. Failed save must not claim success. |
| UX-004 | INTENTIONAL_SAFETY | Present two resources with similar names but different IDs; selection must bind the exact full immutable ID and display enough identity to distinguish them. Ambiguous/unknown ID must block. |
| UX-005 | DEFERRED | For an image with multiple tags, display every tag plus immutable image digest; missing tag metadata must be explicitly shown as unavailable, never guessed. |
| UX-006 | PARTIAL_DEFECT | Invalid menu, choice, index and path inputs must re-prompt at the same selector; blank must cancel where advertised. Assert no Docker/host command or intent mutation occurred during invalid input. |
| UX-007 | PARTIAL_DEFECT | List selectable backup directories and inspect actual manifest/files. Missing, empty, incomplete or wrong-root backup must remain blocked. Selection must not be treated as verification. |
| UX-008 | INTENTIONAL_SAFETY | Test missing backup, protected dependency, stale intent and unsupported mode; each must return a stable blocker code/reason. Recovery and discard intents remain distinct and non-executable unless separately accepted. |
| UX-009 | EVIDENCE_GAP | Wrong path, missing manifest, altered checksum, incomplete file set and mismatched target must all fail closed. Positive path requires independently verified backup contents and a restore/trial result, not mere directory existence. |
| UX-010 | PARTIAL_DEFECT | Force a child command failure that emits BLOCKED; parent must show one concise blocker with child exit/status details, not duplicate contradictory messages. |
| UX-011 | INTENTIONAL_SAFETY | Test default and attached networks separately; both remain protected, with distinct blocker reasons and exact network IDs. No network deletion route is introduced. |
| UX-012 | PARTIAL_DEFECT | Fixture a default network and an attached network; report distinct blocker codes/reasons and preserve both. Regression must fail if reasons collapse into one generic message. |
| UX-013 | PARTIAL_DEFECT | Discover PLE paths from a saved storage report; selected exact paths must be displayed and bound to the current intent. Missing/stale paths must block; no automatic recursive root selection. |
| UX-014 | PARTIAL_DEFECT | Select 1, 2 and 61 explicit files including paths across roots; parser must preserve exact selections and report per-file identity. Duplicate paths may be deduplicated only with explicit identity evidence. No selection itself grants deletion. |
| UX-015 | EVIDENCE_GAP | Run ordinary and explicitly opted-in privileged read-only observation. Record effective UID, PID namespace scope, enumerated/seen/read counts, per-target permission/race errors and complete flag. Privileged mode must never launch automatically. |
| UX-016 | CONFIRMED_DEFECT | Report selector currently advertises comma/space-separated selection but rejected `1, 2` and `1,2`. Decide cardinality explicitly: if multi-select, both forms must select the same two reports; if single-select only, change prompt/error to singular and reject the comma form clearly. Test single, comma, whitespace, out-of-range, duplicate, blank and retry. Do not regress menu 09's multi-file selection. |
| UX-017 | PARTIAL_DEFECT | Menus 16–18 must produce a local report with inventory, mode counts, blockers, authorization and execution_plan state. Any BLOCKED prerequisite must keep execution_plan false; report summary and JSON must agree. |
| FUNC-001 | EVIDENCE_GAP | Build separate recovery and discard intent fixtures. Recovery must require supported backup/restore evidence; discard must require a distinct reviewed disposal policy and approval. Neither intent may be executable through an undocumented path. |
| FUNC-002 | EVIDENCE_GAP | For protected, unknown, vendor-tagged, inherited and conflicting AI/model resources, show exact protection rule/source/dependency. Unknown/conflicting provenance must remain protected or BLOCKED; no name-regex override may silently weaken policy. |
| FUNC-003 | EVIDENCE_GAP | For every selected file identity, collect all supported host/container PID and mount namespace observations. Any inaccessible/unobserved scope, permission error, race or missing collector must leave global Writer status UNKNOWN/BLOCKED. Zero matches in a partial scope must never mean no Writer. |
| FUNC-004 | EVIDENCE_GAP | Independently verify official settings/data/model backup artifacts, manual backup checksums, target identity and restore/trial outcome. Corrupt, incomplete or wrong-target backup must fail. Hash match alone is not restore proof. |
| FUNC-005 | PARTIAL_DEFECT | Synthetic PID sets with readable, permission-denied, vanished and malformed proc entries must produce exact counters whose sum reconciles to enumerated candidates. Complete must remain false when any required scope is unreadable. |
| FUNC-006 | EVIDENCE_GAP | Inject PID exit/reuse, FD close, ENOENT/ESRCH, permission denial and changing file identity during scan. Preserve each error category and before/after identity; race must not be silently ignored or counted as clean absence. |
| FUNC-007 | INTENTIONAL_SAFETY | Unit test 100% coverage of the visible namespace while another namespace is intentionally excluded; result must still say visible-scope-only and global certification false. |
| FUNC-008 | PARTIAL_DEFECT | Discover extensionless HuggingFace SHA blobs only under validated HF structure; reject arbitrary extensionless files outside it. Verify candidate metadata and keep discovery separate from deletion eligibility. |
| FUNC-009 | PARTIAL_DEFECT | Bind and Workspace root fixtures must retain exact source, destination, read/write mode and container dependency. Unknown source or unresolved mount must be marked unresolved and block affected cleanup. |
| FUNC-010 | PARTIAL_DEFECT | Absent optional root must be reported NOT_PRESENT, not traversed and not treated as scan success for a required root. Permission/error and absent-root statuses must remain distinct. |
| FUNC-011 | PARTIAL_DEFECT | PLE classifier fixtures must distinguish token boundaries and suffix variants; unrelated substring matches must not be classified as PLE. Preserve unknown classification. |
| FUNC-012 | PARTIAL_DEFECT | Known vLLM compile-cache fixtures must be classified to the correct cache class; similarly named unrelated paths must not match. Classification alone must not add an allowlist. |
| FUNC-013 | INTENTIONAL_SAFETY | HF cache discovery may report paths, allocation and links, but must never enter deletion allowlist. Assert planner and engine reject HF cache purge even if selected. |
| FUNC-014 | EVIDENCE_GAP | Fixtures with hardlinks across roots, symlinks, bind mounts, Git files and snapshots must report same-file identity and exclusive allocation correctly. Claimed reclaim bytes must be bounded by independently measured filesystem free-space delta; estimates are not guarantees. |
| FUNC-015 | PARTIAL_DEFECT | Conda absent from PATH must report NOT_AVAILABLE; permission failure, timeout and malformed output must report distinct errors. No failure mode may be interpreted as empty/unused environment. |
| FUNC-016 | PARTIAL_DEFECT | Inspect bounded Python/venv candidates from configured roots. Report search roots and coverage; do not claim exhaustive host environment certification. Unknown or active environments remain protected. |
| FUNC-017 | EVIDENCE_GAP | Fixture enabled, disabled, static, masked, unknown and vendor services. Preserve exact unit identity/state and classify unknown as protected/review-required, never disposable by default. |
| FUNC-018 | EVIDENCE_GAP | Correlate PID, start time, cgroup, exact container ID, systemd unit MainPID/ControlGroup, restart policy and startup path. Ambiguous or partial correlation must remain UNKNOWN; no process-name-only ownership proof. |
| FUNC-019 | INTENTIONAL_SAFETY | Unified review may order Docker/storage/cache intent, but must not create a unified destructive apply route. Assert no apply command is reachable from review-only intent. |
| FUNC-020 | PARTIAL_DEFECT | Mutate daemon identity, target ID, policy digest and metadata between plan and execution. Every drift must be detected and block; fresh review cannot authorize stale intent. Existing image-only execution contract remains unchanged. |
| FUNC-021 | INTENTIONAL_SAFETY | Review accepts multiple exact selected resources, but executor remains limited to already-supported image-only scope. Assert container, volume, network and model deletion are rejected. |
| FUNC-022 | EVIDENCE_GAP | Bind fresh ordinary/optional privileged evidence to exact current intent digest and file device/inode/size/mtime. Any drift, missing field, stale report or incomplete scope blocks; evidence is never reusable execution authority. |
| FUNC-023 | INTENTIONAL_SAFETY | Keep-models review must enumerate model roots, Docker mounts, restart policy and dependent resources. Any unresolved provenance/Writer/backup dependency keeps authorization BLOCKED and execution_plan false. |

### Fixed evidence gates for v0.9.7 source-only remediation

- E-01 Writer: per-file identity linked to FD/maps/lsof and all supported process scopes; partial collection remains UNKNOWN.
- E-02 PID namespace: explicitly list observed and unobserved namespaces; no global claim from visible namespace.
- E-03 Mount namespace: record namespace and mountinfo/backing path relationship for each relevant process/container.
- E-04 Deleted open files: detect deleted-but-open FD where permitted; unreadable FD is UNKNOWN.
- E-05 Race: PID start time and before/after process set plus file identity; preserve race errors.
- E-06 Cache identity: compare Device/Inode/size/mtime and link relationships across both HF roots; do not infer equality from same basename.
- E-07 Docker dependency: exact container/image/volume/network/mount IDs, state, restart policy and protected dependants.
- E-08 Model provenance: connect snapshots, blobs, recipe view and model metadata with explicit source evidence.
- E-09 Backup/restore: verify backup artifacts and perform isolated restore/trial without modifying production state.
- E-10 Physical reclaim: measure per-filesystem free/available bytes before and after a separately authorized test; no estimate-as-guarantee.

### Evidence snapshot for this matrix

Menu 09 ordinary report: 61 targets, effective UID 1001, visible PID namespace, permission errors 547–549 in displayed examples, typical maps 379/442 and FD 91/442, zero maps/FD matches, lsof NOT_OBSERVED, complete false, authorization BLOCKED. Privileged report: 61 targets, effective UID 0, permission errors absent in displayed examples, reads near 459/459 and 458/459, zero matches, lsof NOT_OBSERVED, complete false, authorization BLOCKED; Race persisted (including 31 for target suffix 610a8500... and 3 for a494e019...). The terminal displayed only the first 20 target summaries; full 61-target comparison is not claimed.

The 61 selected entries were 28 Host OrcaRouter cache files (indices 161–188), 2 Workspace RadixArk files (189–190), 30 Workspace OrcaRouter cache files (193–222), and one BF16 MTP recipe-view file (223). This corrects the earlier inaccurate grouping; no complete Host-vs-Workspace OrcaRouter identity comparison is established.

Menu 17: inventory 6, Docker review 24, modes 5, host cleanup 8; Docker statuses BLOCKED 7, PROTECTED 11, IN_USE 4, BACKUP_REQUIRED 2; NOT_CERTIFIED, authorization BLOCKED, execution_plan false. Menu 18 reports the same counts and remains NOT_CERTIFIED/BLOCKED. Keep-models and Full Reset remain review-only.

No new privileged observation, cleanup, container stop, Docker restart, deletion, cache purge, or apply is authorized by this matrix. All raw local reports remain outside Git.

### 2026-12-03 source remediation increment

- UX-016: single-cardinality prompt and retry corrected in `cc27ae5f3dd2114825c4cbfe015b1f4846154ec4`; regression commit `b51c5135e7a5a939c7f3721b67fc9c0c99d0579b`. Push CI run 47055773089 at `b538b169251e4a18da83990f522e172128666b3f` SUCCESS. Field NOT_RUN.
- FUNC-006: source increment `76eeb0e2b1d9659e33e7d83fb19ffce632caffde` records PID start time before/after, visible PID set drift, FD device/inode recheck and uncertain PID attribution. Regression fixtures `db89730ca762e990e92af5c1fb78a2a5ab298549`. Same-inode FD reopen and between-snapshot PID churn remain undetectable; no atomic snapshot or global fence. CPU/CI pending at this increment, field NOT_RUN; E-05 remains open.
- FUNC-003/005/007/022: shared multi-target traversal and full coverage remain open. No acceptance or authorization changes.
- Historical ID ranges UX-018–049 and FUNC-024–040 remain UNRESOLVED_HISTORY pending original definitions; FUNC-041 withdrawn, FUNC-042 tentative/unverified. Do not count these as defined candidates.

### WP1-02 shared target traversal increment

- Previous race increment exact HEAD ce96c04b03f3a4d64c969a263b08371c7bc73b84 passed push CI 47058255801 after fixture repairs. FUNC-006 remains PARTIAL; no atomic lifetime proof.
- FUNC-003/005/022: fe3abe058b4c10e694f860b9394b3a3e0155aabf adds identity-indexed shared PID maps/FD scan; 77ffe9fbcd35cb65d104438203df698aa858f597 adds per-target namespace evidence; ca41b4f33ff9074a8c12d457ffe8ef45a088c1d5 routes multi-target Wizard reports (ordinary and opt-in elevated subcommand); 53149ff971c2bb33d8f182e42e1b47a6fd331b54 adds fixtures. Legacy single-target scan and deletion contract retained. Hardlink aliases preserved individually; shared errors apply to every target, not independent counts. LSOF remains per target, namespace and Docker snapshots separate. Target metadata checked before/after scan and after LSOF; transient drift remains possible. No global fence; complete false and authorization BLOCKED. CI exact SHA and field acceptance remain separate; E-01/E-02/E-03/E-04/E-05 remain open.

### WP1-04/05/06 observation and summary increment

- Prior HEAD ac3082d162178898c180be3f576f2c46d68e0c2c push CI 47058897686 SUCCESS.
- FUNC-003 / E-04: 30f0efdeaab7a3a3f8f2a66b63f98dfaceb9e44c records selected FD link count before/after identity recheck and distinguishes UNLINKED_OBSERVED from a mapping path suffix hint. Unstable PID/link count remains UNVERIFIED. Pre-existing deleted objects absent from selected identity set are not covered; no global deleted-open inventory.
- FUNC-007 / E-02: 3b79916e88c78e52b5f4211eaea2323fe94bfb86 records independent PID/mount namespace and NSpid reads, lifetime checks, per-PID coverage and unknown external scope. Mountinfo/backing-path and exact cross-snapshot ownership correlation remain open (E-03).
- UX-002 / FUNC-005: 41ba915530e426b0e5a86324031c084342eeb08c adds total/shown/omitted counts and all-target status totals. Per-path matches may repeat hardlink observations; shared errors must not be summed as independent events. Fresh blockers preview and other mode summaries still require audit.
- Regression fixtures de4780a623c1412f868c054982d8f2488c70aa7d cover unlinked FD using a temporary file, partial namespaces and 61-target preview. CI pending at this record; field NOT_RUN. All evidence gates remain open; authorization BLOCKED, complete false, no apply scope change.

### WP1-05 mount correlation increment

- Prior HEAD b3f061445bedae50a856cb2f10481ee63a8f5290 push CI 47063570525 SUCCESS.
- FUNC-003/006/007/018/022: 87a01b1b34ee6e5c645e5856dff7ae0eb6f00a28 adds FD mount ID and stable PID attribution; 1576007758aa896c3230b6192177999a61086166 adds mountinfo parser and lifetime-checked namespace-local correlation; 289dfcb6436421a563cb809fc5648fd1987c9055 adds parser, mismatched device and namespace drift fixtures. Mount source is not proof of host backing path. Cached mount tables and separately sampled FD data cannot establish atomic mount identity, mount ID reuse or host/container ownership. E-03 remains PARTIAL, field NOT_RUN; authorization BLOCKED. No version or destructive scope change.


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


### WP1-C source acceptance (2026-12-05)

- Compact codec `9c862167b1af0bcd92182885e1d97423455bbefb`, Wizard persistence boundary `6f11b97f7be34c9a9ce995dc4bfab29ddc97b9b1`, core tests `754266511816b8b4bf3de2395ab8df168e37ec74`: CI 47506021103 SUCCESS, 183 tests OK (7 compact).
- Alias normalization, numeric reference ID and encoder self-round-trip `e22ef80b7fcd28a2b6f7da4e207ac6eb4378e7df`; integration tests `72808ec3bdab6b4ad494e89fe5c7506c14f8c65f`: exact-SHA CI 47506246694 SUCCESS, actual job 145631078791 logs 187 tests OK (11 compact, 13 LSOF retained). Menu V legacy/compact logical compare, 09-to-16 fresh paths, 14/15 evidence ordinary/privileged and alias round-trip tested with mocked observations. Generic rp.save/load/digest, executable plans, backups, CLI and engine unchanged.
- Synthetic 61 targets per ordinary/privileged scope with 80 PID entries: actual serialized legacy 6,337,373 bytes; compact 261,478 bytes (95.87% smaller). Round-trip, logical digest, summary, hash-first, sidecar, 0600, missing/null/empty distinction and negative references covered. No real report size, total scan latency, peak memory or hardware claim. External consumers of compact raw JSON require compatible decoding; legacy files are not rewritten.
- WP1-C SOURCE_CI_PASS within planned synthetic scope; WP1-D integration and field reacceptance preparation next. Preserve all Candidate IDs and E-01–E-10. No actual DGX observation or cleanup. v0.9.6 FEATURE_FREEZE / SOURCE_ONLY; overall NOT_CERTIFIED; authorization BLOCKED; execution_plan false; global_writer_fence UNVERIFIED; production_release BLOCKED; user_cleanup NOT_RUN. Documentation HEAD CI separate from source acceptance.

### WP1-D integration evidence (2026-12-06)
See [WP1-INTEGRATION-ACCEPTANCE.md](WP1-INTEGRATION-ACCEPTANCE.md) for all 40 IDs and E-01–E-10 traceability; [WP1-FIELD-REACCEPTANCE.md](WP1-FIELD-REACCEPTANCE.md) for operator-driven read-only retest. 192/192 tests (5 WP1-D) passed at source/test SHA 171184aed55098cf37e3c70afa47f65fa8602e31, CI 47515595974. No Candidate definitions or field acceptance upgraded; all gates OPEN. No new deletion permission.
