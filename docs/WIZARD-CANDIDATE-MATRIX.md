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
