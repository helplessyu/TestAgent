# OpenCode dependency reuse implementation plan

**Goal:** Reuse installed OpenCode tool dependencies while keeping tools, skills, sessions and evidence isolated per case.

**Approved design:** The preceding chat proposal: versioned cache, matching manifest and lockfile, serialized initialization, directory junctions on Windows with a copy fallback. No model sessions or tool directories are shared.

**Execution:** Implement directly in the existing checkout, preserving all pre-existing changes. No commit or unrelated refactor.

- [x] Add failing filesystem tests for cold/hot reuse, version changes, damaged cache, three concurrent initializers, copy fallback and safe case-directory removal.
- [x] Add `tools/opencode_dependencies.py`: version discovery, version/lock/platform cache identity under ignored `.runs`, process lock, installation validation, native npm bootstrap, isolated manifest/lock staging and dependency linking. Reuse an already installed matching project dependency tree when available.
- [x] Call the helper from the common `OpenCodeProcess._execute` entry, before launching the agent. Keep existing process ownership and permissions. Write dependency preparation timings beside case evidence.
- [x] Run focused and repository tests. Verify the real installed OpenCode can load tools with the cache, without model calls; compare cold and hot preparation, three concurrent startups and cache integrity.
- [x] Document cache location, invalidation and diagnostics in README.

Review focus: partially initialized caches must not be published; different versions must not share dependencies; tools and bridge credentials stay local; cleanup must remove links without deleting cache contents; startup failures must remain explicit.

## Verification

- 13 dependency tests cover real filesystem reuse, concurrent initialization, isolated tools/manifests, cache repair, copy fallback, safe removal, shared launch integration, and deadline handling. Each feature/regression was first observed failing.
- Actual OpenCode 1.19.5: three separate processes initialized one shared cache, loaded and executed the probe tool through junctions, and left 3,672 cache files unchanged. Repeated-phase dependency preparation took 0.671 seconds; the complete no-model probe launch took 2.109 seconds. See `artifacts/opencode-dependency-validation/summary.json`.
- Actual npm installation with no seed: cold preparation 7.594 seconds, hot preparation 0.235 seconds; imported the installed plugin and exercised its schema helper. See `artifacts/opencode-dependency-validation/cold-install.json`.
- Final full suite: 430 tests, 403 passed, 24 skipped, 3 errors. Existing errors are `DataControlTests.test_release_requires_verified_cleanup_before_unlock`, `DataControlTests.test_shared_case_cannot_close_the_document_data_control`, and `CaseBoundaryTests.test_child_can_borrow_but_cannot_release_parent_lease`. All three independently reproduce with dependency calls explicitly forbidden: attachment cleanup receives an unexpected string instead of a row object. No unrelated cleanup changes made. See `artifacts/opencode-dependency-validation/regression.json`.
- Review caught a phase-budget issue; all subprocesses and lock waits now share the phase deadline, with regression tests for a busy lock and link-timeout fallback. Windows byte-range locks now acquire before any write, avoiding an initialization race. Review found no remaining important issue.
- Windows sandbox forbids junction creation and correctly exercises copy fallback; unrestricted temporary-directory checks verified actual junction creation and removal. No model calls or business database operations were used.

Ruling: initialize lazily at the common launch boundary rather than adding dependency work to CLI parsing or database batch setup. The cross-process lock ensures one initializer, and initialization consumes the existing phase budget.
