# Browser progress and evidence budget

**Approved goal:** Use real streamed step_start events for phase-local round reminders (70% and 87.5%, normally 28/35 of 40); add a soft reminder per 10 read-only probes since a successful evidence record/session change; preserve elapsed-time hints. At the user's explicit follow-up request, remove the exact-parameter/output-hash repetition detector and its dedicated state/tests. Tool failures must also receive budget reminders. Never infer PASS/FAIL from probe counts, snapshots, URL changes or CLI success.

**Design:** Browser workers spool stdout into a system-temporary file with an independent read handle, retaining communicate() ownership of stdin/stderr and existing process termination. Incrementally decode complete JSONL events and preserve full/partial stdout. Other OpenCode consumers retain their existing I/O. Consolidate existing prompt rules for immediate per-expectation recording and no unauthorized reversal/test inputs.

**Constraints:** Reuse current checkout; no business-specific selectors, additional model calls, new dependencies or business database writes. Preserve phase deadlines, abort causes, worker ownership and cleanup. Audit related code and remove superseded implementations rather than retaining alternatives.

- [x] Reproduce missing real-round/probe/error reminders and live event delivery with deterministic tests.
- [x] Add bounded live stdout observation preserving output, cancellation and input handling.
- [x] Integrate phase-local soft hints and consolidate existing execution instructions.
- [x] Run focused/full regressions and a scoped review; document actual verification limits.

## Verification

- The exact-parameter/output-hash detector, its `_observations` state and six dedicated tests were removed. Updated README and the earlier reminder plan to remove its obsolete policy.
- New coverage verifies real 28/35-round warnings without treating tool calls as rounds; diverse read-only selectors and ineffective clicks do not reset the probe counter; successful evidence/session operations and phase changes reset appropriate state; completed checks suppress reminders; rejected tools and failed evidence capture still receive budget hints without recording false evidence or exposing private host errors.
- Real synthetic worker tests verify live event delivery before worker exit with 25KB stdin, full stderr/stdout, incremental UTF-8 and split JSON lines delivered once, temporary-file cleanup on read-handle failure, and partial output/cause preservation after cancellation.
- Scoped independent review found a RuntimeError evidence-capture reminder gap. Reproduced it, fixed it, and added unexpected-error privacy coverage. Final focused suite: 14 passed.
- Final complete offline suite: 490 tests, 461 passed, 26 skipped, 3 existing attachment-cleanup fixture errors: `test_release_requires_verified_cleanup_before_unlock`, `test_shared_case_cannot_close_the_document_data_control`, and `test_child_can_borrow_but_cannot_release_parent_lease`. No new failures. Whitespace checks pass.
- No model calls, business database access or rerun of the five historical scenarios. Tests establish the host mechanism and instruction delivery, not a guarantee that a model will record all expectations before its limit. Genuine business mismatches still follow the original expected results.
