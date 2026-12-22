# Generic Platform Boundary and Equality Exclusions

**Goal:** Keep framework planning, SQL validation and Data Control independent of 4gaBoards account schemas; explicitly enable existing platform integration. Compile safe equality exclusions as conservative unconditional unique keys.

**Approved scope:** User approved the audited list of changes. Prompt files stay unchanged. No live database migration, model calls or browser execution during implementation. Existing business columns, constraints and indexes stay unchanged.

- [x] Add regression tests: generic mode accepts arbitrary table schemas, requires no fixed account credentials and never loads platform fixtures implicitly.
- [x] Move account/sandbox/API/browser/storage implementations under `adapters/fourgaboards`; generic callers dispatch through explicit `E2E_PLATFORM` selection.
- [x] Remove account table/column/length rules from generic SQL planning and validation; retain them in selected platform policy.
- [x] Split generic SQL registry from explicit platform policy and installer selection; keep protection intact.
- [x] Recognize supported structured equality exclusions, dropping predicate only to overapproximate conflicts; retain fallback for unsupported semantics.
- [x] Run focused and full offline tests and a fresh review. Document configuration and remaining supported-schema limits.

Independent implementation: equality metadata/compiler, SQL registry/install, Python platform boundaries. No shared-file edits except disjoint methods of `tools/direct_environment.py`.

## Execution record

- Moved platform account, sandbox, API, credential, route, file/media implementations into adapters/fourgaboards; removed original implementation files and updated imports. Generic entry points dispatch explicitly.
- Installer and runtime share project .env/environment settings; installed policy, frozen private/public plans and browser dispatch enforce platform identity.
- Safe structured equality EXCLUDE metadata is compiled as unconditional tuple unique locks; unsupported operators/expressions/collations remain conservative.
- Standard identity/sequences are generic; custom next_id() trust belongs exclusively to the selected adapter.
- Full offline regression: 604 tests run, 582 passed, 22 skipped. After adding final public-plan dispatch guard, 32 focused boundary/stage-four/browser tests passed. Logs: artifacts/generic-platform-tests.log and artifacts/generic-platform-final-boundary.log.
- Independent read-only review found no actionable issue in scoped platform/SQL/exclusion changes. Later route/default-function/client-boundary edits received focused regression verification.
- No real model/browser/database calls, no migration deployment, no business table column/constraint/index changes, no commits or external publication.
