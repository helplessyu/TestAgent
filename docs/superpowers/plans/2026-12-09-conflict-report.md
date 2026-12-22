# Preprocess conflict report

User scope: code changes and offline tests only. Reuse Markdown preprocessing and stop after resource analysis; do not start real runs.

- [x] Add `preprocess --conflict-report`, leaving normal preprocessing unchanged.
- [x] Export `conflicts.json` after planning, using the existing resource conflict rule. Include document scopes, conflicting pairs, and incomplete/failed input status; do not include SQL or credentials.
- [x] Verify mixed read/write scopes, exclusivity, failed documents, report export and phase boundaries with offline tests; document usage.

The existing preprocess entry already stops before resource service setup and stage-four execution. No extra workflow or browser switch is required. Pair expansion is opt-in so the normal plan retains its document/resource representation.

Validation: new report tests failed before implementation; 36 focused tests passed afterward. Offline suite: 554 tests, 532 passed and 22 skipped. Changed-file whitespace checks passed. No real preprocessing, model requests, database operations or browser test runs were started.
