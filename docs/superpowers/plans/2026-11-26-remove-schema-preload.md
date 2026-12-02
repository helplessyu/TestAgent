# Remove Fixed Schema Preload Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Let OpenCode choose table inspections and use the selected basic/enriched tool mode for every inspected table.

**Architecture:** Delete the five-table preload and initial schema prompt payload. Only successful actual db table tool calls populate inspectedTables; DirectDataAgent continues rejecting writes to uninspected tables. Keep sandbox, planning budgets, execution and repair unchanged.

**Tech Stack:** Existing Python unittest, Chat2DB HTTP bridge and OpenCode SQL adapter.

**Spec:** The user approved the second-step scope described in this chat, then explicitly requested implementation.

## Global Constraints

- No business database writes or schema changes for verification.
- Reuse this checkout and preserve unrelated existing changes.
- Delete stale preload prompts and the old preload test; update current documentation.

## Review Focus

- Preparing an OpenCode session must not issue database metadata requests before tool calls.
- Both basic and enriched tool modes must register only the tables actually inspected.
- Failed table inspections must not authorize writes.
- Existing uninspected-table write rejection must remain effective.

### Task 1: Remove preload and verify actual tool inspection

- [x] Replace the preload test with a failing no-eager-query regression and add real dispatch coverage in both modes.
- [x] Remove preload construction, prompt instructions, payload and related validator/tool wording.
- [x] Update current README and record this change as superseding the previous plan's preload boundary.
- [x] Run affected tests and full offline suite with loopback access and a canonical system temporary directory; scan active sources for stale preload references.

No paid model calls or automatic commits. Actual model-driven events remain a separate live validation if not run.

## Verification

- Both new regressions failed against the former eager preload before implementation.
- Affected tests: 70 tests, OK, 2 opt-in tests skipped.
- Full offline suite: 318 tests, OK, 14 opt-in tests skipped. No paid model calls or business writes; a real model-driven case/event trace was not run.
- Independent targeted review found no important issues; no eager schema queries or artificial inspection registration remain, and uninspected-table rejection is intact.
- Active production source scan found no remaining preload references; scoped whitespace check passed.
