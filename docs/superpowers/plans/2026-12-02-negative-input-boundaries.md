# Negative test input boundaries

**Goal:** Apply the user's owned / existing foreign / absent distinction to resource pages, and distinguish browser-generated inputs from database fixtures throughout Agent instructions.

**Design:** The shared resource-page validator reads only existence and case ownership. Resource navigation permits absence only when no other-case registry claims the ID, including retired rows. Credentials, API probes, references, samples and cleanup retain strict ownership. Invalid bigint inputs cannot identify existing bigint rows. Database failures never imply absence. Keep existing business tables, triggers and write protections unchanged.

**Scope:** All supported resource pages and both browser implementations use the existing shared page validator. Assessment, browser execution, data planning and README describe the same input/fixture distinction. Plain inputs such as text, dates and malformed values do not acquire artificial database prerequisites. API probes keep their existing policy, including observation of this case's deleted registered rows.

**Execution:** Use the current checkout and preserve unrelated changes. No live batch, model call, schema mutation or commit is needed.

- [x] Reproduce missing page rejection with an in-memory SQL fixture; cover owned, foreign, other case, absent, retired and bigint bounds. Confirm probe observation retains its original registration requirement.
- [x] Update the existing shared page validator; preserve probe, identity, write, reference, sample and cleanup gates. Remove the unused experimental helper.
- [x] Align Agent instructions and documentation for all transient/negative inputs, including page-created records tracked by existing triggers.
- [x] Run focused and full offline regressions; review SQL boundaries and all page-validator callers.

## Verification

- New regression module: 12 tests pass, exercising emitted SQL against an in-memory database. No business database or model calls.
- Focused boundary/probe run: 39 tests, 1 skipped, no failures.
- Full suite outside the restricted socket/path sandbox: 460 tests, 432 passed, 25 skipped, 3 existing errors. The same errors were already documented in `2026-12-01-browser-entry.md`:
  - `test_data_control.DataControlTests.test_release_requires_verified_cleanup_before_unlock`
  - `test_data_control.DataControlTests.test_shared_case_cannot_close_the_document_data_control`
  - `test_document_scope.CaseBoundaryTests.test_child_can_borrow_but_cannot_release_parent_lease`
- Those fixtures supply strings instead of attachment row objects to `cleanup_attachments`; unrelated cleanup code was not changed.
- Reviewed both browser backends, planning navigation and explicit navigation callers: all reuse `validate_case_page`. Database lookup failures propagate; another case's retired registrations are not treated as unclaimed IDs; a retired own registration cannot authorize access to a reused existing ID.
- Existing global and project AGENTS.md already include all requested deletion-responsibility rules; no duplicate instruction blocks added.

## Approved URL matching follow-up

- Reproduced skipped ownership checks for project settings subpaths, resource-name case variants and repeated slashes before changing production code.
- Match the resource ID segment at the start of the path, allowing subpaths and repeated slashes; match resource names without case sensitivity and normalize the table name. SQL ownership/existence logic is unchanged.
- Added coverage for foreign, owned and absent project settings targets; case/slash variants across cards, boards and projects; 5,000 leading zeros; and negative bigint overflow. The negative-input module now has 15 tests.
- Focused regression: 31 tests passed. Full regression: 463 tests, 435 passed, 25 skipped, the same 3 existing attachment-cleanup fixture errors listed above. No business database or model calls.
