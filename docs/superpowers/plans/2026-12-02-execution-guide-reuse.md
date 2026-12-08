# Execution Guide Reuse Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for inline implementation.

**Goal:** Remove two repeated execution tool rounds by injecting the same case's verified preparation guide.

**Approved design:** Preparation still loads the native skill and live core guide. Execution inherits only a verified READY phase with confirmed callback shutdown. Bind the handoff to run/case identity; verify skill source/copy and saved core/model hashes before injecting the summary. Record inheritance separately from native loading. Keep phase separation, budgets, page observation and evidence requirements unchanged. No cross-case cache.

**Files:** `tools/opencode_browser.py` owns loading and verification; `tests/test_opencode_browser.py` covers normal inheritance and changed/foreign evidence; `tests/test_browser_progress.py` covers preparation reset; `README.md` documents provenance.

- [x] Add regression tests and observe expected failures (missing execution skill event and invalid handoffs).
- [x] Implement phase handoff and remove conflicting loading instructions.
- [x] Run focused offline regressions: 75 passed, plus one added agent-instruction test passed. Check whitespace and review changes.

**Verification:** Normal execution succeeds without skill/core tool events. Eight invalid handoffs are rejected: changed raw core, saved summary, source skill, copied skill, current summary, run identity, case identity, or missing verified preparation. Existing missing-skill/core, event ordering, evidence, progress, HTML budget, planning and worker event tests pass. Local HTTP bridge tests required running outside the network-restricted sandbox. No live models or business database were accessed; time savings remain unmeasured.

**Constraints:** Keep unrelated work. No database changes, new retry policy, preparation budget changes or paid model runs. Offline tests do not measure time savings.
