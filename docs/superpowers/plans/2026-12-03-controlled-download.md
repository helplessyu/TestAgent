# Controlled Download Implementation Plan

**Scope:** Add formal-execution browser_cli download <selector>, evidence-only destination and bounded read-only summaries. Preserve the running batch: implementation/tests stay in system temporary staging; export an unapplied patch for activation after the batch ends, as requested by the user.

**Native finding:** Installed agent-browser 0.39.1 download <selector> <path> fails on Windows because canonical paths use a Chrome-incompatible verbatim prefix (official issue #1659 / PR #2632). It only returns the chosen destination, not suggestedFilename. A local smoke test confirms normal native click with a host-supplied --download-path works and retains the browser-saved filename. Use that route behind the controlled download command; no native binary changes, CDP, eval, credential extraction or request replay.

**Files:** tools/browser_download.py handles directory validation, polling and summaries; tools/browser_cli.py validates the public command; BrowserSession/AgentBrowserEvidence set the per-case download directory before browser launch; formal guide and tool description document the command. Tests cover confinement, single click, real files, format/limit handling and local-browser download.

- [x] Add failing tests for controlled downloads and bounded summaries.
- [x] Implement support; planning/preparation cannot trigger downloads.
- [x] Verify CSV/text, archive names without extraction, encoding errors, byte limits, link/path rejection, partial files, timeout, filename preservation and unchanged budgets.
- [x] Run focused regression and native local-page smoke tests; independent review clean; export an unapplied patch.

**Verification:** Final related suite: 130 tests run, 127 passed and 3 opt-in tests skipped. The final native local-browser CSV/TGZ smoke test was separately enabled and passed. No paid model or business database calls. Reviewed fixes include precise ZIP signatures (CSV starting PK remains CSV), CSV fields up to the scan budget with parser settings restored, and excluding downloaded PNGs from page screenshot indexing. File evidence accepts CSV/TGZ/GZ and empty text/archive files only within the case downloads directory; originals and manifests are linked to formal checks.

**Deployment state:** Applied to D:\桌面\e2e on 2026-12-03 at the user's request after confirming the test executors had stopped. All reviewed content hashes matched on application. Project regression: 130 tests, 127 passed and 3 skipped; the real local CSV/TGZ download and loopback tool bridge tests separately passed. The empty-download evidence assertion uses the resolved path so Windows sandbox path redirection is handled. The C-drive staging directory is removed after project verification. Patch, baseline hashes and deployment verification remain under artifacts/controlled-download-fix-20261203.

**Bounds:** Summary text <= min(snapshot budget,6000). Text scans limited to 8 MiB; report exact counts only for complete scans. Archive listings bounded by 1000 entries and 8 MiB decompressed data, with explicit truncation; never extract or open members. SHA-256 is complete only for files within the 8 MiB scan budget; larger files explicitly report hash_status=scan_limit with no hash. Original evidence remains unchanged. No automatic click retries or business/paid-model runs.
