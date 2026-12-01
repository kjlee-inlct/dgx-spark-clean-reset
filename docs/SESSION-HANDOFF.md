# Permanent handoff v0.9.4
Repository main. Read README, ROADMAP, SAFETY-CONTRACT, DGX-ACCEPTANCE and RELEASE-CHECKLIST.
Run CPU tests before changes. Do not claim hardware pass from mocks or reports without observed evidence.
First operator step: bash scripts/preflight.sh on DGX as ordinary user. Review sensitive output before sharing; do not commit reports.
Actual cleanup remains restricted by existing Wizard gate. Never expand delete scope solely because backup exists or a trial report is present.
Next: inspect baseline, reconcile actual PLE and Docker provenance, perform isolated recovery trials, fix defects, then assess v1.0. No automatic reboot.

Read docs/V091.md and ROADMAP.md for remaining patch series. No actual hardware evidence yet.

Read docs/V092.md; image deletion requires matching restore evidence. Volume deletion remains blocked.

Read docs/V093.md. Namespace observations and matching backup do not authorize purge. Next integrate read-only review into Wizard; hardware evidence required before expanding destructive scope.

Read docs/V094.md. Integrated review only, actual full reset remains blocked. Next solve recovery/reclamation gaps and obtain actual DGX evidence.
