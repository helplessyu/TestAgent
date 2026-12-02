# Review Follow-ups Implementation Plan

> **For agentic workers:** Use executing-plans, test-driven-development and verification-before-completion.

**Goal:** Fix the confirmed review findings while retaining rollback and uncertain-execution semantics.

**Scope:** Unknown sample-column requests return a completed structured error; samples are bounded in PostgreSQL before transport, with explicit oversized-value/row omission markers; observations only include short categorical values, booleans and native enum columns. Acquire the existing shared cleanup lock before reading the preflight baseline; this does not serialize shared writers. Persist FAIL versus UNCERTAIN for formal setup using one shared classification with workflow reporting.

**Constraints:** Preserve case-only sampling and credentials protections; no new masking or per-table JSON logic. No business DDL. New live tests use only their own records. Keep unrelated code and fresh-session budgets unchanged. No model calls or automatic commits.

- [x] Reproduce unknown-column error followed by successful correction in one planning session.
- [x] Add observation noise and persisted formal-setup outcome regressions.
- [x] Implement the scoped fixes; add live oversized text/JSON sampling regression.
- [x] Run affected/full tests, review, reinstall management SQL and verify rollback/lock cleanup.

## Verification

- New regressions failed before fixes: unknown sample columns, noisy observations, persisted STARTED outcomes, 16KB text/JSON samples, and the old installed function's lock release after sentinel rollback.
- Affected Python tests: 64 tests, OK, 4 live tests skipped before installation.
- Full suite with E2E_PREFLIGHT_INTEGRATION=1: 339 tests, OK, 14 unrelated opt-in tests skipped. Includes all four own-data PostgreSQL integration tests.
- Updated management SQL installed through the existing guarded installer. The live lock test proves the shared cleanup lock survives subtransaction rollback; it does not claim exclusion of concurrent shared writers.
- Large sample values/rows return explicit valid JSON omission markers before transport, without adding business-value masking. Native reference-ID behavior is unchanged.
- Independent targeted review found no important issues; scoped whitespace check passed. No model calls or automatic commits.
