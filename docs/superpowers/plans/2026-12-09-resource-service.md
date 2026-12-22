# Resource service implementation plan

> Implement inline with superpowers:executing-plans and test-driven-development.

Goal: deliver local setup/teardown resource APIs to stage④; database SQL remains private to this process.

Architecture: stdlib threaded loopback HTTP + a running dictionary and active resource counts protected by a mutex; database calls run outside the mutex. Reuse resource_locks occupancy rules, validated frozen SQL and the current Data Control installation. No browser dispatcher, new dependency, migration, database integration-test script, shared fixture chain or cookie protocol.

Contract: `main.py serve <preprocess-plan.json> --port 8765 [--runtime ...]`; `GET /plan`, `POST /documents/<id>/setup` with request_id, `POST /documents/<id>/teardown` with lease_id and browser_stopped=true. Bearer token generated per process, stored only in private service connection file. Delivery plan exposes document/source/targets/resources/order and auxiliary URLs, never SQL. Setup request IDs are idempotent for the process lifetime; stale lease IDs cannot clean a newer execution. 409 RESOURCE_BUSY can be queued by④; RESOURCE_DIRTY_LOCKED is terminal for that attempt. Service does not poll or dispatch browsers.

Runtime: validate source and plan hash; revalidate SQL policy, bindings, real metadata and compiled scope before starting the batch. New runtime UUID each execution, fixed preallocated business IDs reused only after confirmed cleanup. SQL teardown uses transaction-local cleaning identity, no string replacement. Unknown/global remains exclusive and unsupported historical writes still fail.

Failures: reserve before DB work; SQL errors/count mismatch must be confirmed rolled back, closed and durably recorded as ROLLED_BACK before unlocking. Every DIRTY, uncertain response and failed terminal persistence retains occupancy and evidence. A separate dirty occupancy index is deduplicated by lease ID and retained during cleanup retries; only durably successful cleanup releases both indexes. Setup in progress blocks teardown. Sanitized SQLSTATE/table/column/constraint or file error diagnostics are persisted and included in error responses. Per-service batch lock blocks old entry points; restart refuses an existing reservation instead of silently recovering. Normal shutdown requires no running entries. No lease expiry; unresolved DIRTY journals retain the application batch lock and block restart.

- [x] Add unit tests for plan redaction/tampering, stale sources, conflicts, concurrent reservation, idempotency, stale teardown, rollback/uncertainty and shutdown retention.
- [x] Implement private plan loader and resource lifecycle, reusing existing conflict logic; no second SQL parser.
- [x] Add database adapter with atomic checked setup and generated cleanup + run sealing; no ledger deletion fallback.
- [x] Add HTTP transport, CLI serve entry and local HTTP tests with fake DB.
- [x] Update README, scan redundant paths, run targeted and full regression; no paid models or formal browser testing.

Verification: targeted 36 tests passed; final full suite ran 622 tests, 595 passed and 27 skipped. Real existing PostgreSQL/Chat2DB checks confirmed committed setup, count-mismatch rollback with zero residue, generated teardown plus atomic run seal, safe repeated cleanup, repeated frozen setup with fresh ownership, and full authenticated loopback HTTP plan/setup/retry/teardown flow. All temporary business rows cleaned and application batch locks released. Ad-hoc evidence stayed in system temporary directories; no DB integration-test script or migration added. Independent read-only review found no blocking/high-risk issue. Fixed startup failure removing another service's connection file; uncertain batch start retains reservation. Removed obsolete preprocess pending flags and shared duplicated lifecycle envelope validation with the old runner.

Remaining integration: stage④ browser dispatch and UI ownership Cookie handling are outside this step. The new service only binds explicit SQL connection ownership; do not infer that untagged UI-created rows are automatically tracked or cleaned. No automatic crash recovery/force-unlock endpoint is provided; unfinished journals and application lock intentionally stop restart.

Subsequent setup retry contract: confirmed rollback plus successful run closure is persisted as ROLLED_BACK and releases occupancy. The same request_id always receives422, including after restart or repeated teardown; teardown itself returns CLEAN for this terminal state without rerunning SQL. Uncertain cleanup remains DIRTY and occupied. Unit and loopback HTTP regressions cover this distinction.

Confirmed SQL cleanup failures return a server-side rollback/stop proof with SQLSTATE diagnostics; file path/permission validation failures can report stopped failure before SQL cleanup. Both remain DIRTY and occupied. Timeout or malformed responses also retain occupancy. No live data cleanup is part of this code change.
