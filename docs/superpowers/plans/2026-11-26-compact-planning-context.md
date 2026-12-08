# Compact planning context

Implement the approved design inline with TDD; no paid model or real scenario run.

- [x] Compact only model-visible API results: retain target identity and nonempty format fields (type/scope/data), preserve nested JSON nulls, omit sessions/full responses/full snapshots; retain complete local evidence.
- [x] Return explicit PROBE_UNCERTAIN → stop all tools and immediately output FAIL instructions, including restarted planning sessions. Keep host unsettled validation.
- [x] Deduplicate planning/tool guidance, keep temporary-account guidance in 2–3 permanent lines, replace the broad upstream skill with a self-contained project variant and accurate provenance/hash.
- [x] Remove obsolete references, update tests/docs, measure deterministic text/response sizes, run regression tests and focused review.

## Verification

- Final suite: 370 tests, 19 opt-in/environment skips, no failures (`.runs/compact-context-full-tests.log`). No paid model or real scenario/API runs.
- Same offline request: assembled prompt 4115 → 1684 characters (-59.1%); skill 6444 → 2053 (-68.1%); api-probe description 1150 → 445 (-61.3%); chat2db_cli description 1332 → 380 (-71.5%).
- Applying the compact projection to the previous run's stored create/update/delete observations reduced characters by 61.4% / 79.0% / 82.4%. These are text-size comparisons, not measured model-token or runtime improvements (`.runs/prompt-size-after.json`).
- Regression coverage verifies inline activity fields, nested null preservation, session omission, complete local evidence, terminal failure instructions, permanent three-line account rules, project provenance and staged-skill tampering rejection.
- Focused review identified malformed 2xx create JSON failing after PASS persistence. A regression reproduced it; create target shape/ID and compact projection are now verified before marking PASS. Unexpected shapes remain UNCERTAIN and block later writes across sessions.
