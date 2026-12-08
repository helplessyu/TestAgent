# Preparation Tool Completion Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for inline implementation.

**Goal:** Finish preparation after its recorded tool round, without requiring a final text-only model round.

**Approved scope:** User authorized removing the unused final round if confirmed. All 81 preparation logs have one following model round. That round's median is 2.065s (range 0.843–2.86s); the broader record-to-phase-end median is 5.116s (range 4.175–6.08s). These are different timing intervals, not uniform per-case costs or guaranteed savings.

**Design:** A host-recorded preparation result, completed native record_preparation event, and matching step_finish form the terminal boundary. Signal controlled worker completion; reuse confirmed process-tree shutdown. Verify all events through that boundary, preserve full stdout/stderr and usage, and confirm callback shutdown before handing off. Keep ordinary cancellation, errors, skill/core checks, execution completion and existing budgets unchanged. Missing/failed tool events cannot trigger completion.

**Files:** tools/opencode_browser.py detects and validates the terminal round; tools/opencode_process.py supports optional controlled completion; tests/test_opencode_browser.py and tests/test_worker_events.py cover evidence and real subprocess shutdown; README.md documents phase completion.

- [x] Reproduce missing-final-text rejection and add controlled-stop tests.
- [x] Implement terminal boundary and process completion; remove text-finish requirement for verified preparation only.
- [x] Run focused offline regressions: 115 tests passed; no live model/database calls.

**Verification:** Covers missing host evidence, failed record event, mismatched round, absent terminal event, late next-round output, reset before execution, a real sleeping subprocess stopped before timeout with stdout/stderr retained, and unconfirmed shutdown remaining an error. Existing guide inheritance, skill verification, SQL/planning process behavior, cancellation and UTF-8 streaming regressions pass. Local HTTP bridge tests ran outside the network-restricted sandbox. Actual live time savings remain unmeasured.

**Review fix:** Controlled shutdown can truncate a raced next-round JSON line. Parsing tolerates that partial line only after the exact recorded terminal step_finish has been parsed; execution.json marks discarded_partial_tail. Complete public events remain available for usage accounting. Added a red-to-green acceptance regression with a late step_start and truncated JSON tail.
