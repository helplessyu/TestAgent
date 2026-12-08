# Architecture cleanup implementation plan

> Execute inline with superpowers:executing-plans. The user approved the cleanup scope on 2026-11-24.

**Goal:** Remove retired browser and shared-fixture implementations, decouple active runtime services, and report exact line changes against the start of this cleanup.

**Architecture:** Keep per-case sandboxes, Data Control, parallel execution, both active browser backends and SQL generators. Document scope manages sandbox ownership; adapters use a shared OpenCode tool protocol. Database connection, ownership queries and business queries have separate responsibilities.

**Constraints:** Preserve existing uncommitted work. No database DDL or data changes. Remove retired features with their tests, configuration and documentation. Temporary artifacts live in the system temporary directory. Repository SQL is migration SQL only.

## Tasks

- [x] Pin per-case document behavior and removal of the shared-data CLI option with regression tests.
- [x] Delete legacy browser code, its dedicated tests and prompt, unused SQL skill and history configuration.
- [x] Remove shared-fixture preparation, verification, CLI switches and report rendering; retain sandbox leases, DIRTY quarantine and independent case execution.
- [x] Separate shared OpenCode protocol and environment query responsibilities; centralize document case iteration used by sequential and parallel entry points.
- [x] Update active documentation; move historical SQL artifacts outside the project; make all test temporary directories use the system temporary directory.
- [x] Run retained tests and review imports, dead references, database artifacts and exact added/deleted line counts.

## Verification focus

- A failed or still-running browser must retain DIRTY ownership and renew its runtime before the next case.
- Document exit and interrupts must still close or quarantine the sandbox.
- SQL preparation must retain frozen-plan and ownership verification.
- Both browser backends and both SQL generators retain their runtime entry points.
- Report totals include document metrics exactly once and preserve failure exit codes.

## Execution notes

- Reuse the current checkout: most active files are untracked or modified, so a new checkout would omit the current application.
- Baseline: 310 tests, 2 failures, 48 errors, 13 skipped in the sandbox; loopback socket access is denied in multiple errors. Do not classify those failures as introduced by this cleanup without reproduction.
