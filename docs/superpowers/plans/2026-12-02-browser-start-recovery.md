# Bounded browser initialization recovery

**Approved scope:** Recover initialization only: after a transient initialization failure, stop and verify the old session, then create a fresh session and retry initialization once within the same phase deadline. Never replay navigation, form submission, login or other business actions. Unrecoverable session failures abort the owning OpenCode stage and preserve normal evidence/cleanup handling. Keep existing global deletion-responsibility instructions without duplicating them.

**Design:** Reuse Windows Job Object ownership already used by OpenCode, moving its low-level helpers into one shared module. Keep a browser-owned job alive across CLI invocations so daemon/Chrome descendants remain attributable after a CLI timeout. Graceful close has a bounded force-stop fallback that verifies the owned job becomes empty. Other platforms keep graceful close and fail closed when forced ownership cannot be established. A session failure latch and cancellation event prevent further model-driven retries; final cleanup has a separate bounded budget.

**Workspace:** Continue in the current checkout, preserving unrelated work. No business database writes, model calls, package installation or commits are required for verification.

- [x] Reproduce initialization recovery, retry exhaustion, failed stop and stage-abort behavior with failing tests.
- [x] Share existing process ownership helpers and add browser-owned process-tree termination with verification.
- [x] Implement one fresh initialization retry, session failure latch and prompt OpenCode cancellation for execution/planning.
- [x] Migrate affected fixtures, run focused tests, verify real owned child-process cleanup and local-browser behavior, then run the full offline suite.

## Verification and review

- Initialization recovery, no retry for nontransient failures, exhausted phase budget, failed-stop DIRTY reporting, no navigation/login replay, execution/planning callback cancellation and abort-vs-success race have regression coverage. Failed tests were observed before the corresponding recovery/cancellation changes.
- Real Windows process tests verified that detached children remain owned after the CLI exits, CLI timeout retains descendant ownership, and force-stop leaves another session's process tree alive.
- `E2E_LOCAL_BROWSER=1` focused run: 63 tests passed, including normal local-page login/session switching and real Chrome force-stop after a simulated close-command timeout, followed by fresh-session initialization. Subsequent cancellation-race regression and affected session tests also passed (19 tests).
- Final full suite: 477 tests, 448 passed, 26 skipped, 3 previously documented attachment-cleanup fixture errors. Errors remain `test_release_requires_verified_cleanup_before_unlock`, `test_shared_case_cannot_close_the_document_data_control` and `test_child_can_borrow_but_cannot_release_parent_lease`: fixture strings reach `cleanup_attachments` where row objects are required. No new suite failures.
- Scoped independent review confirmed the process ownership/recovery boundaries; its sole cancellation-vs-successful-exit race finding was reproduced and fixed with a post-communicate abort check. No important findings remain.
- Existing global and project AGENTS.md already contain the requested deletion-responsibility rules. Windows helper duplication was removed by moving the existing implementation to `runtime/process_ownership.py` and updating its consumers/tests. No backup files, dependency installation, business database access or model calls.
- Forced process-tree recovery is implemented for Windows. Other platforms retain graceful close and fail closed if it cannot confirm shutdown; no PID guessing or process-name-wide termination was added.

## Approved recovery-proof and diagnostics fixes

- A missing owned Job now returns no force-stop confirmation. Each browser retains its originally generated session identity: when recovery points a new instance at a previous session, killing the new instance's helper CLI Job cannot prove the old daemon stopped. Graceful close confirmation remains accepted; failed confirmation prevents `recover_owner` from deleting business data.
- Execution and planning callbacks save the controlled abort cause before signaling cancellation. Both worker-cancellation paths preserve that cause in the final IntegrationError; each new stage clears the previous cause.
- Command budget expiration and subprocess timeouts are classified as `BROWSER_COMMAND_TIMEOUT` before generic OSError handling.
- Added 6 regressions and strengthened existing cause-propagation tests. Observed failures before implementation; focused regression: 38 passed. Full regression with `E2E_LOCAL_BROWSER=1`: 483 tests, 456 passed, 24 skipped, the same 3 attachment-cleanup fixture errors named above. Real local Chrome lifecycle and owned process-tree tests pass. No business database or model calls.

## Approved resource-release fixes

- Planning's temporary skill reader now closes in a finally block after either successful or failed guide reads, explicitly reclaiming its Job handle. Audited the other AgentBrowserEvidence constructors: session lifecycle and checkpoint recovery already close their instances.
- Windows CLI execution now explicitly closes stdin even when ownership assignment, resume, termination or waiting raises, while retaining the bounded kill/wait and owned descendant cleanup behavior.
- Added failing-then-passing regressions for guide reader cleanup on success/failure and real child stdin closure on create_job/resume_process failures. Focused suite: 25 tests, 24 passed, 1 skipped.
- Two real native planning guide reads retained zero Job handles after return. Full suite with local Chrome enabled: 485 tests, 458 passed, 24 skipped, the same 3 existing attachment-cleanup fixture errors. No new failures, model calls or business database access.
