# Replace fixed targets with case ownership

Goal: Keep case ownership, faithful original actions and evidence-backed results; remove fixed actor/page/list and naming/plan-boundary restrictions.

- [x] Add failing tests for owned identity switches after READY, owned alternative pages, redirects, flexible account names and earlier-created owned parents.
- [x] Remove fixed-board/list capture and membership execution branches; use generic FK/registry ownership. Keep browser origin, credentials, original-step and evidence protections.
- [x] Run targeted/offline tests and one brief read-only review. No paid model or original scenario runs.

Completed: removed READY identity/scope locks, initial board/list/fixture capture gates, static navigation claims, card target binding, target username/email templates, same-plan preferences gate, and the obsolete membership-specific Python/SQL executor. Both browser backends use runtime/case_pages.py for app origin and case-registry page provenance; retired owned entities remain valid deletion-result pages. Generic FK ownership, signed isolation, original-step/evidence rules and budgets remain.

Validation: 102 targeted tests passed (1 opt-in skipped); final full offline suite 307 tests, 294 passed and 13 skipped (`.runs/case-boundaries-full-final.log`). A Windows loopback connection interruption in an earlier run passed isolated retest and final suite; no related implementation was changed. Static review found no important issues. Guarded SQL migration removed the obsolete installed function (`.runs/case-boundaries-install.log`). No paid models or original scenario reruns were used.
