# Continue after failed cases

**Goal:** Record terminal FAIL results and continue later cases in sequential and parallel runs, preserving cleanup isolation and resumable results.

**Plan (inline, TDD):**
- [x] Replace the stop-on-failure regression with FAIL→PASS continuation and restore checks; cover document reports and quarantined-owner manifests.
- [x] Commit terminal PASS/FAIL outcomes; permit DIRTY advancement only after the existing runtime has isolated the old owner and opened a new lease. Retain old pending cleanup manifests.
- [x] Remove checkpoint-specific quarantine halt and report-driven failure halt; register renewed owners before external writes. Preserve explicit interruption/infrastructure aborts.
- [x] Update current documentation, run focused/full tests, and review the affected execution boundaries. No paid model or scenario rerun requested.

**Recovery boundary:** Keep the existing explicit `--resume` cleanup gate: all saved owner manifests must be reclaimed before resuming after a process interruption. Same-process continuation uses the already verified fresh runtime; restart recovery does not bypass a failed cleanup or drop its manifest. The README states this distinction.

**Verification:** Final full suite: 364 tests, 19 opt-in/environment skips, no failures (`.runs/continue-failed-full-tests.log`). Focused suite: 41 tests, 1 opt-in skip. End-to-end in-memory CLI checks prove FAIL→PASS continuation across two documents, failure retention on resume, and nonzero final exit status. Dirty-checkpoint tests prove renewed ownership is recorded before opening the new sandbox and the old browser cleanup manifest survives. Fresh review caught restored document status being overwritten by a new PASS record; shared restoration now preserves FAIL in sequential and parallel reports. No real-model or business-database runs.
