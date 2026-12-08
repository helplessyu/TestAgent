# Continue after DIRTY

**Goal:** DIRTY remains visible in case/document/batch reports but does not stop independent cases or other workers.

**Design:** Quarantine the old document ownership in Data Control (closed with DIRTY result, resources retained, signed old tokens revoked), restore slot identity, renew the browser/data environment, and open a fresh owner for following cases. Keep original per-case cleanup results and residual registry. Finish dirty batches without leaving a scheduling lock. Do not perform recovery, manual reruns or real-model tests.

- [x] Add failing tests for same-document continuation, later-document dispatch and truthful reports.
- [x] Add Data Control quarantine operations, runtime renewal and non-blocking DIRTY reporting/scheduling.
- [x] Run offline and no-model database lifecycle checks; review whole change once.

Validation: final offline suite 303 tests, 290 passed and 13 opt-in skipped (`.runs/dirty-continue-full.log`). Final no-model lifecycle/process tests: 7 passed (`.runs/dirty-continue-live-final.log`). In the two-worker probe all four documents executed despite all four injected DIRTY results, report.halted remained false, batch.status remained DIRTY and the scheduling lock was released. The fixture cleaned only its generated rows after proving retained DIRTY ownership; it did not rewrite recorded results or rerun user cases.

Installed checked-in SQL using the guarded transactional installer, evidence `.runs/data-control-install-91bcc03f-729a-4635-8b44-5181a2d1a515`. No user scenario or paid model was run. Identity switching was explicitly deferred by the user.

Review: caught and fixed unsigned stale-request attribution. Production sandbox factories now require and verify signed application ownership (including serial execution); an unconfirmed unsigned worker cannot be detached as if isolated. Old signed owners are closed without deleting residual records, and late requests are rejected. Runtime renewal deep-copies credentials and replaces browser/data handles. Final read-only review found no further important issues.
