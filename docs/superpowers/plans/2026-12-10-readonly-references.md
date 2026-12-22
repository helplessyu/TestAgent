# Shared read-only references implementation plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan in the current workspace.

**Goal:** Allow owned test rows to reference existing, explicitly approved read-only parent rows without granting parent writes.

**Architecture:** Keep `readonly_reference_tables` separate from, and a subset of, `protected_tables`. PostgreSQL checks the actual parent record and its write guard; Python uses the same database check for the adapter's explicitly configured parents. Ordinary parents retain ownership checks and INSERT sentinel exceptions retain their existing scope.

**Tech Stack:** Python unittest, PostgreSQL PL/pgSQL, existing platform adapters.

**Spec:** The user's approved shared-reference proposal in this chat: 4gaBoards approves only `core`, not `migration` or `migration_lock`; no global zero exemption; preserve child ownership, cleanup and parent read locks.

## Constraints and review focus

- Do not modify business columns, constraints or indexes; do not deploy to the application database.
- Missing parents, unapproved parents and missing/disabled write guards must fail closed.
- Generic mode must not infer permissions from business table names; shared non-ID unique keys use the same existence rule.
- Existing ordinary-parent positive-ID and ownership checks remain; no expressions execute in Python validation.
- Policy mismatch must request migration; locks must include shared parent reads.

## Tasks

- [x] Add failing tests for configured shared references, zero/nonzero keys, absent records, ordinary parents, unapproved protected tables and missing guards.
- [x] Implement platform configuration, subset validation and a database existence/guard check shared by Python and triggers.
- [x] Verify the SQL against an isolated disposable PostgreSQL instance, including successful owned-child cleanup and rejection of protected-parent writes.
- [x] Update README, run relevant and full offline regressions, review the final changes.

## Execution record

- Approved design retained in the current workspace because this task builds on existing uncommitted platform and ownership changes.
- Real database migration and failed-document reruns are outside this implementation turn.
- Fresh review identified conditional guards and numeric-looking text keys; both reproduced as failing tests and corrected. Replica mode also requires effective write protection.
- Final verification: 619 tests, 597 passed, 22 skipped, no failures/errors. Includes disposable PostgreSQL with networking disabled and automatic container removal; no live application database migration or model calls.
