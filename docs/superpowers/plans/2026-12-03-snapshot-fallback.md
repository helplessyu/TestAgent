# Snapshot Evidence Fallback

**Approved scope:** Fix host evidence capture when snapshot itself fails on an otherwise operable large page. Preserve URL ownership checks, screenshots, phase separation, budgets and original verdict requirements. Do not infer a particular native overflow cause from exit code 1.

**Design:** Catch only snapshot BrowserCommandError with BROWSER_COMMAND_FAILED. Require URL and a nonempty screenshot; optionally collect title and text from the requested selector or header. Save/return snapshot_unavailable, the original error and a bounded fallback_text (<= min(snapshot_chars,6000)); never label that text as an accessibility snapshot or issue element refs. Other errors, deadlines and screenshot failures remain failures. Forward degraded-evidence metadata through preparation/check receipts without changing verdicts automatically.

- [x] Add failing observation and record receipt regressions.
- [x] Implement fallback in BrowserSession.observe and metadata propagation in OpenCodeBrowser.
- [x] Update formal large-page guidance and run related regressions.

**Verification:** Related suite: 129 tests, 126 passed and 3 opt-in tests skipped. A separately enabled real Chrome local-page test passed against a >1 MiB, 1001-card-shaped fixture with only the snapshot error injected; URL, title, header and screenshot collection used the real CLI. Covers bounded/scoped text, optional text absence, mandatory URL/screenshot, start/timeout/unknown-error propagation, preparation READY/FAIL, check receipt metadata and foreign-source rejection. No paid model or business database calls; the original business scenario was not rerun.

**Independent review:** No actionable findings; 10 focused tests passed during review.

No paid model or business database runs are needed. Use the current D-drive project; no separate C-drive development copy.
