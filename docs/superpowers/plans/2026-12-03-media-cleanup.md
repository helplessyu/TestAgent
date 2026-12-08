# Avatar and background file cleanup

Track avatar/background directory history independently of current business JSON, including INSERT, UPDATE and DELETE. Only case-owned rows may contribute; old paths remain after replacement/deletion. Shared or unsafe paths must reject cleanup. Missing configuration, Docker failures and unconfirmed removals keep DIRTY. Business schema stays unchanged; tracking lives in data_control.

Use explicit host roots E2E_USER_AVATAR_ROOT / E2E_PROJECT_BACKGROUND_ROOT, or E2E_FILE_STORAGE_CONTAINER for the existing named-volume application deployment. Container cleanup is restricted to the two known application roots with mount verification and link rejection. Reuse a common local directory deletion helper with attachment cleanup; remove duplicated path checks. Preserve originals in evidence uploads.

- [x] Add failing host tests for both media types, shared/link/missing-root failures and cleanup confirmation.
- [x] Add registry/trigger history, guarded confirmation and database cleanup gate; wire cleanup, configuration and docs.
- [x] Run unit regression, install with zero active runs, verify real database history and owned physical files in both volumes, retain unrelated control files. No model calls.

Verification: 83 focused offline tests, 74 passed / 9 opt-in skips; real database + both named-volume media suite 7/7 passed, including cross-case sharing rejection, replaced/cleared avatar history, pending-file database gate, cleanup after business deletion, and unrelated directory preservation. Trigger migration installed and verified; no business schema changes, no model calls. Independent review: no material findings. Evidence: artifacts/media-cleanup-20261203/verification.json. Existing unregistered historical files and pre-commit orphan files remain outside registry scope; no whole-volume sweeps.

Architecture review: moved Docker mount/exec/receipt handling from media orchestration into the existing file_storage module; SQL policy now imports the neutral directory rule directly, removing dependency on attachment cleanup. Removed redundant attachment filename validation already performed by directory_target. No new runtime files, registry changes or migration required. Focused regression: 35 tests, 32 passed and 3 opt-in skips.
