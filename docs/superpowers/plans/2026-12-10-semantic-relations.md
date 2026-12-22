# Semantic Relations Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task. User approved inline implementation after the three design additions.

**Goal:** Infer and cache metadata-validated logical relations without business mappings in the generic core.
**Architecture:** One catalog snapshot and one batched model request, a database-isolated JSON cache, and one installed Data Control relation snapshot shared by ownership and lock compilation. Unknown relationships and unsupported exclusions remain conservative.
**Tech Stack:** Python, unittest, PostgreSQL PL/pgSQL, existing DeepSeek client.
**Spec:** `docs/superpowers/specs/2026-12-10-semantic-relations-design.md`

## Global Constraints

- Do not change business table columns, constraints or indexes; do not deploy migration to the live database during implementation.
- Model results take effect immediately after structural validation and stay pending human verification.
- No historical business-row lookups to resolve logical relation keys.
- Keep current uncommitted work; implement in the supplied workspace without moving or committing unrelated changes.

## Review Focus

- Cache must not cross databases or silently override physical foreign keys or human rejection.
- Unsupported EXCLUDE constraints must retain exclusive fallback.
- Zero creator compatibility is INSERT-only and confined to the platform policy.
- Unique-key read/write hashes must agree; unparseable keys remain exclusive.
- Missing migration must fail before model calls or data preparation with an actionable message.

### Task 1: Catalog, inference, persistence

- [x] Write failing tests for valid inference, cache hits, schema drift, invalid targets/types/keys, model uncertainty, and human rejection.
- [x] Implement `tools/logical_relations.py`, `ModelClient.infer_relations()`, `prompts/logical_relations.txt`, and expanded catalog metadata.
- [x] Verify the focused tests.

### Task 2: Shared consumers and constraints

- [x] Write failing tests for shared ownership checks, exclusion fallback and non-id key lock overlap.
- [x] Merge validated relations into environment metadata and planning evidence, remove hardcoded relation mappings from Python, integrate snapshots and reports into preprocessing/runtime.
- [x] Verify the focused tests.

### Task 3: Database protection, compatibility and migration

- [x] Write tests for migration gate and PostgreSQL integration scenarios, retaining opt-in live tests.
- [x] Add generic registry and checks in `tools/data_control.sql`, isolated 4gaBoards sentinel policy, and installer/startup verification.
- [x] Verify relevant offline tests, run full offline regression, and obtain a fresh review of this change.

## Execution ledger

- Design approved with exclusion fallback, isolated sentinel policy, unique-key reads, and explicit migration errors.
- Disk investigation was read-only. No C-drive files or caches were deleted; all implementation outputs stay in D-drive workspace.

- Final verification: `python -X utf8 -m unittest discover -s tests -q`: 578 run, 556 passed, 22 skipped, 0 failures/errors. Output: `artifacts/semantic-relations-tests.log`.
- Fresh review found stale-plan replacement, non-id naming registry gaps, unsupported equality semantics, and reservation timing issues; regressions reproduced and fixes verified. Required unresolved non-id fields now retain ownership and exclusive guards.
- PostgreSQL migration and real model calls were not executed; installer composition tested offline. Real registration/trigger behavior remains to be validated after deliberate deployment. Existing admin report was not regenerated.
