# Controlled upload implementation plan

**Goal:** Permit execution-only uploads of host-generated case fixtures without exposing arbitrary host paths.

**Design:** browser_cli upload <selector> <JSON declaration>. A declaration has filename and exactly one of text, builtin (empty/png), size_bytes (zero fill). Host creates a unique child of uploads, validates names and links, bounds text to 6000 UTF-8 bytes, generated files to 8 MiB, and each case to 16 files/32 MiB. Invalid content and extensions remain usable for negative tests. No arbitrary file reads, base64 decoding, network fetching, or archive extraction. A manifest preserves hash, size and attempted upload outcome even on failure. File originals/manifests join existing observation evidence. Native input selection is not proof of application import success.

**Files:** tools/browser_upload.py owns fixtures and native upload; tools/browser_cli.py validates stage and dispatch; tools/opencode_browser.py shares upload/download evidence; contracts/browser.py accepts confined empty upload evidence; guide/tool description document usage. Existing attachment cleanup remains responsible for registered application files; requires mapped E2E_ATTACHMENT_ROOT. Evidence fixtures remain available for review.

- [x] Write failing tests for successful file selection, rejected host paths/options/phases, name/link/size/count limits, failure evidence and check linkage.
- [x] Implement bounded fixtures, replace download-only evidence state with shared file evidence, and document usage.
- [x] Run focused regressions and native hidden-input smoke test; review changes for redundant logic. No business database changes or paid model calls.

**Verification:** Final focused suite with E2E_LOCAL_BROWSER=1: 121 tests passed, no skips. Includes actual hidden-input JSON/empty-file selection, native downloads, formal evidence linkage, stage gates and existing attachment filesystem cleanup tests. git diff --check passed. Independent review found JSON escape expansion conflicting with the old argument cap; reproduced and fixed with a bounded 40000-character upload declaration envelope, retaining the parsed 6000-byte text limit. No material cleanup omissions found. Original business import and real application attachment lifecycle have not been rerun; no business database or paid-model calls.
