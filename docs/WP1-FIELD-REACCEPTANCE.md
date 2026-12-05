# WP1-D DGX field reacceptance — v0.9.6

Status: PREPARED / FIELD_NOT_RUN. This is an operator-driven read-only procedure, not permission to execute cleanup or privileged observation. See WP1-INTEGRATION-ACCEPTANCE.md and DGX-ACCEPTANCE.md. Preserve current services, model data, Docker resources, OS, GPU drivers, network and Git source.

## 1. Preconditions and stopping rules

- Verify trusted checkout of fix/v096-field-review; record git branch --show-current, git rev-parse HEAD and git status --short. Compare with the latest documented accepted SHA and exact push CI; if changed/dirty/untrusted, stop and review. No automatic reset, checkout, pull or sudo. The tested source/test SHA is 171184aed55098cf37e3c70afa47f65fa8602e31; later documentation-only heads require their own CI.
- Record operator, UTC time, OS/kernel, driver/CUDA/Docker versions, existing GPU/service/dashboard/SSH/network health and available filesystem space locally. Do not publish raw values or credentials. Run existing read-only preflight if appropriate; record baseline report path/hash. Do not stop/restart services to improve coverage.
- Launch from trusted repository as ordinary user: python3 wizard.py. If already root, do not represent the resulting report as ordinary. No automatic elevation. Use existing intended config and record its logical digest privately.
- Stop on unexpected execution request, changed safety policy, wrong target, corrupt checksum/reference, unexpected service disturbance, storage exhaustion, or any authorization/execution plan inconsistent with review-only scope. Preserve evidence; do not retry blindly or use --apply. A failed observation is not permission to delete.
- Before any optional privileged observation, explicitly decide whether to consent at that menu's OBSERVE prompt. Verify checkout first. Blank or any other text declines; record NOT_RUN. Failed sudo/timeout stays UNVERIFIED. Do not run the entire Wizard with sudo.

## 2. Wizard collection sequence

For every saved report, record menu, local file basename, SHA256 sidecar, UTC time, UID/scope and outcome. Full JSON is optional and stays local; select n to avoid dumping private content.

| Step | Menu/input | Expected evidence and checks |
|---|---|---|
| F01 | 10; select known storage roots by number, blank additional root | Root provenance, present/missing/error, candidates and inode/allocated data. Select only intended four known root groups; overlapping roots must not be summed. |
| F02 | 09; report; select F01 report; select two exact representative files | Ordinary report first; confirm exact paths/identities and coverage. If appropriate, independently consent OBSERVE for privileged comparison; otherwise NOT_RUN. |
| F03 | 09; report; same reviewed storage report; select all 61 intended files if still present | Ordinary + separately consented privileged; preserve path set and identity, compare all rows, not first 20. If count differs, record actual selection and reason; do not force stale paths or assume previous count. |
| F04 | 11 | Cache inventory and allocation, HF observe-only; no purge. |
| F05 | 04/07; exact resource selection; 01 inventory | Immutable identities, protection/retained dependencies, distinct network blockers; no changes. |
| F06 | 12; 13 and selected service details | Conda/Python independent; runtime PID/cgroup and candidate ownership, service MainPID/ControlGroup; no environment/command-line sharing. |
| F07 | 14/15; intent; select only intended resources/roots; recover or discard review | Non-executable intent and distinct contract; no image apply or policy edit. For 15, no host paths are selected by that branch. |
| F08 | 14/15; evidence; select corresponding intent; filter exact path and select eligible files | Fresh metadata and intent digest, ordinary then explicitly consented optional privileged; page limit 50, use filters in separate runs if required. Do not claim one packet covers all 61 if it does not. If intent has no eligible host targets (common for 15), record NOT_RUN and blocker, never fabricate candidates. |
| F09 | 16; select F03 ordinary 09 report | Only paths reused; fresh ordinary observation, optional explicit OBSERVE; no stale evidence authorization. |
| F10 | 17 then 18 | Fresh inventory review only, preservation and blockers; no menu09 target re-observation, no privilege prompt, NOT_CERTIFIED / BLOCKED / execution_plan false. |
| F11 | V; compare; select two verified reports | Actual file SHA256 and logical digest comparison. Different captures normally differ; compare same-document only for identical logical evidence. V system/plan review as appropriate; no apply. |
| F12 | L | Local report/backup/session/log listings, no decoding or execution implied. |
| F13 | B/R/Q/S | Separate auxiliary stage after review; keep existing dry-run/review contracts, no apply, no restore to production. Record NOT_RUN if not performed. |

Historical 61 selection: Host OrcaRouter 28, Workspace RadixArk 2, Workspace OrcaRouter 30, BF16 MTP recipe view 1. These are historical counts, not forced expectations. Prior 17/18 counts likewise historical only. Preserve reports and do not modify prior legacy reports.

## 3. Local integrity and comparison (D-09)

From trusted checkout, use core.wizard_evidence.load_report for compact and legacy reports (not raw json.load for logical data). Verify sidecar against exact bytes before decode. Legacy without sidecar: NO_RECORDED_HASH, not authenticated. Compact requires sidecar. Local hash detects corruption, not malicious replacement of both file and hash. Use reset_plan.digest for logical digest. Do not call save_report to overwrite previous reports.

Example local extraction, with an explicit existing menu09 filename (replace placeholder before running; no sudo):

```bash
python3 - 'reports/REPLACE_WITH_REPORT.json' <<'PY'
import json, sys
from pathlib import Path
from core import wizard_evidence as ev
import reset_plan as rp
p = Path(sys.argv[1]).absolute()
doc, meta = ev.load_report(p)
summary = ev.summarize(doc)
print("integrity", meta["integrity"], "file_sha256", meta["file_sha256"])
print("stored_bytes", p.stat().st_size, "logical_digest", rp.digest(doc))
print("logical_json_bytes_defined", len(json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8")))
for k in ("effective_uid", "scope", "complete", "authorization", "observation_coverage", "shared_scan", "target_summary_coverage", "all_target_status_counts"):
    if k in summary:
        print(k, json.dumps(summary[k], ensure_ascii=False))
PY
```

The logical_json_bytes_defined metric is explicitly the stated serialization, not necessarily exact legacy rp.save bytes. For exact legacy-equivalent bytes use the current rp.save serialization in a private temporary directory and measure its file size, without rewriting original evidence; delete only that temporary analysis copy through normal temporary-directory lifetime. Record format and size metric separately. Do not equate stored bytes with peak RAM.

For each scope independently extract selected/distinct/valid/invalid paths, per-target [device,inode,size,mtime_ns], identity_after_scan and identity_after, status, maps/FD match counts and errors, namespace scope, Docker status and LSOF status/PIDs. Compare all selected paths locally by exact path and identity; changed/missing identities form separate rows. Alias match counts may repeat, use unique_identity_match_counts; shared errors count once per scope, never sum across per-target copies. PID initial/final/stable and maps/FD read denominators are separate from namespace pids_seen/read. LSOF counts use distinct paths; status_counts may count selected rows including duplicates. Missing keys mean UNKNOWN, not zero. Preserve TIMEOUT partial stdout only locally. Record LSOF budget and elapsed phase separately from total observation runtime. 120 s is LSOF budget only; elevated subprocess timeout is 300 s. Compare independent scopes by coverage, not identical PID set assumptions.

For whole-session elapsed and maximum RSS optionally launch ordinary Wizard via /usr/bin/time -v python3 wizard.py if installed; this includes operator input and other menus, not per-observation or privileged child peak RAM. Use one menu per session if comparing measurements, record operator wait and scope; do not claim exact scan-only time or elevated RSS. Report started_at/finished_at for batch scope where present. No automatic instrumentation or service changes.

## 4. Acceptance checklist

| Criterion | PASS condition for observation procedure | Otherwise |
|---|---|---|
| Selection | exact intended paths and full identity; actual valid/invalid counts explained | FAIL/UNVERIFIED |
| Shared scan | one traversal, error counts reconciled, alias counted separately | FAIL/UNVERIFIED |
| Namespace/Docker | scope and failures explicit; no ownership overclaim | FAIL if false certification |
| LSOF | timeout/skipped/partial distinguished; budget and elapsed recorded | FAIL if missing interpreted as absence |
| Scope | ordinary/privileged independent, explicit consent or NOT_RUN | FAIL if automatic sudo |
| Persistence | valid sidecar, successful logical decode and digest; original unchanged | FAIL on integrity/resolve error |
| Intent | fresh identity and original intent digest; stale paths rejected | FAIL if stale evidence accepted as authority |
| Modes | 16 fresh paths; 17/18 current inventory; BLOCKED, execution_plan false | FAIL if executable review |
| Safety | global_writer_fence UNVERIFIED, no cleanup, protected services unchanged | STOP/FAIL on violation |

PASS for a diagnostic procedure does not close E-01–E-10 or certify hardware. 100% visible coverage does not prove global absence. Real performance improvement remains unmeasured until compared on device. Record PASS/FAIL/UNVERIFIED/NOT_RUN per step and per scope; attach sanitized counts and digest metadata only. Keep raw JSON, paths, PID details, credentials, logs and backup data outside Git. If a defect is reproducible, record SHA/menu/input class/expected/actual and minimal sanitized fixture; distinguish environmental limitations from source failures.

Final status remains overall NOT_CERTIFIED, authorization BLOCKED, execution_plan false, global_writer_fence UNVERIFIED, production_release BLOCKED, user_cleanup NOT_RUN. This document does not authorize destructive operations or release.
