# Planning Repair and Transaction Preflight Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans, test-driven-development and verification-before-completion.

**Goal:** Feed repairable answer, policy and PostgreSQL candidate errors back to OpenCode without committing preflight rows.

**Architecture:** Use a specific planning-output exception only at the final-answer boundary. Keep two fresh-session attempts. After local validation, RunResources passes raw INSERTs to an data_control subtransaction with database-trigger registration that calls apply_setup, forces deferred checks, records the registration delta and rolls back via a dedicated sentinel. Never expose raw PostgreSQL messages or detail. Preserve infrastructure failures and formal setup behavior.

**Spec:** User approved implementation of items 1–4 in the preceding review, retaining previous scope/quality/cost constraints. Session continuation is excluded.

## Constraints and decisions

- Business columns, indexes and constraints remain unchanged. Database triggers own registration and guards; preflight uses existing data_control management functions.
- Preflight guarantees no persisted candidate business rows or resource registrations, not unchanged sequences or arbitrary external effects.
- Inspect existing trigger/default metadata before live business-table preflight; tests only create their own data.
- Reuse apply_setup for owner validation, locks and write context; do not duplicate execution policy.
- Candidate diagnostics contain SQLSTATE and object names with controlled explanations, never MESSAGE_TEXT, DETAIL or SQL text from server errors.
- Retry data exceptions, integrity exceptions and explicitly selected SQL shape/type errors. Missing capability, ownership, authorization, timeouts, cancellation, network and malformed responses fail immediately.
- Distinguish normal completed answers with bad/empty content from truncated streams/budget failures.
- Record attempt, error_stage, status and repaired; repaired means passed planning/preflight, not formal setup success.
- No paid model calls. Preserve unrelated checkout changes and do not commit them.

## Tasks

- [x] Add failing tests for format retry, local/DB retry, infrastructure non-retry, counts and evidence; add typed parser boundary regressions.
- [x] Implement answer error classification and the bounded repair loop with evidence.
- [x] Implement dry_run_setup adapter and management SQL function with separate sentinel, rollback, count delta and safe diagnostics; verify installation capability.
- [x] Run affected tests, independent targeted review and the full offline suite.
- [x] Install the management function with existing guarded installer; exercise real PostgreSQL rollback and failures using only self-created records, verify zero persistent candidate rows/registrations, and update README.

## Review focus

- Repaired output must still pass all policy/ownership checks; rejected candidates never reach formal setup.
- No blanket retry of IntegrationError or generic INVALID_OUTPUT.
- DB error responses must prove rollback and identity before classification; infrastructure errors never consume a model repair attempt.
- Successful rollback must not hide real sentinel collisions or deferred constraint failures.
- Failed attempts remain visible even without lifecycle.json; final FAIL never becomes repaired success.

## Verification results

- Affected regression suite: 102 tests, OK, 2 opt-in tests skipped before live verification.
- Final complete suite with E2E_PREFLIGHT_INTEGRATION=1: 334 tests, OK, 14 unrelated opt-in tests skipped.
- Real PostgreSQL checks: successful candidates report the registration delta excluding an existing own seed; NOT NULL (23502), invalid boolean (22P02), UNIQUE (23505), and deferred UNIQUE all roll back. Failed and successful candidates leave zero candidate user/prefs rows and registrations. Stubbed planning then repairs a real DB-rejected candidate and passes preflight without committing it.
- Live test cleanup uses RunResources.release, including local-lock release. The initial fixture cleanup omitted lock release; after verifying the own run's CLEAN result, its stale test lock was removed and both tests passed. No production cleanup behavior changed.
- Checked user_account/user_prefs metadata: no custom triggers; live fixture IDs are explicit, so their next_id defaults are not invoked. Deferred-constraint fixture DDL is confined to data_control and rolled back.
- Guarded installation succeeded after verifying no active runs/batches. Only management schema changes were installed. No model calls, session continuation or sandbox changes.
- Independent targeted review found no important issues. Stale active behavior wording removed from README; scoped whitespace check passed.
