# Browser preparation/execution phases

> Execution: inline using superpowers:executing-plans; final read-only review only.

**Goal:** Automatically hand off at the existing READY boundary, with independent model turn/time budgets and the same case-owned browser and sandbox.

**Architecture:** Keep one BrowserSession per case and rotate the callback bridge between tasks. Launch two fresh OpenCode tasks in sequence: preparation may create prerequisites and record READY/FAIL; execution receives the original case plus verified preparation/target/current URL, performs actions and immediate checks. Each task uses existing BROWSER_MAX_TURNS/BROWSER_TIMEOUT independently. Confirm each task callback bridge stopped before handoff; close the browser once, after completion or failure. Preserve both phase evidence and the existing combined events/report interface.

**Scope:** tools/opencode_browser.py, tests/test_opencode_browser.py; reuse current BrowserConfig and Data Control lifecycle. No real-model run, recovery, manual rerun, attachment changes, or scheduler changes.

- [x] Add failing tests for two tasks, distinct deadlines, stable browser, handoff, phase-gated tools, failure/timeout short-circuit and usage evidence.
- [x] Implement sequential phases, concise phase prompts and host-verified transition; remove the single-task execution path.
- [x] Adapt existing callback fixtures, run focused tests and offline regression; replay evidence without model calls.
- [x] Read-only review and record validation.

Ruling: Existing turn/time settings apply to each phase, with no new configuration surface. This isolates budgets but can increase total calls; no efficiency or pass-rate improvement is claimed without a later authorized real run.

Ruling: Each phase gets a fresh callback token/bridge and must confirm callbacks stopped before handoff, preventing delayed preparation callbacks from reaching execution. Browser/session/sandbox remain shared.

Validation: 297 offline tests, 285 passed and 12 opt-in skipped (`.runs/browser-phases-full.log`); final focused 11 tests passed (`.runs/browser-phases-final.log`). Tests cover READY handoff, preserved browser and actor, separate deadlines/turns/permissions, missing/failed preparation, timeout in either task, callback stop failure, partial evidence, usage accounting and exhausted-preparation-deadline handoff. Read-only final review found no important issues. No real models, business DB mutations, scenario runs, recovery or reruns were performed for this change.

Ruling: Handoff URL comes from the host-captured preparation evidence; no browser command runs against the exhausted preparation deadline. Actor is retained separately from supplemental data. README documents independent per-phase defaults and the combined upper bound.
