# Browser context budget

**Approved scope:** Return a concise formal-execution guide using the existing model_output mechanism, retaining the complete live native guide and both SHA-256 hashes. Persist every get html output as evidence; return at most min(snapshot_chars, 6000) characters with full size/truncation metadata and instructions to narrow selectors. Preserve snapshot and individual network-request budgets, permissions, phase separation and original expectations.

**Implementation:** Reuse the shared guide/evidence plumbing and add one formal guide alongside existing browser tools. The planning guide remains specific to read-only SQL planning. Evidence paths support audit, not unrestricted model file reads. No new configuration or dependencies.

- [x] Reproduce full formal-guide injection and missing HTML evidence/budget with failing tests.
- [x] Implement concise formal guide, shared full-output evidence persistence and HTML-only cap.
- [x] Verify hashes/full evidence, local follow-up reads, smaller configured limits and unchanged snapshot/network detail limits; update related tool instructions/docs.
- [x] Run focused/full offline regressions and document verification limits; no paid model or business batch required.

**Verification:** Focused regression: 60 tests passed. Full offline suite: 494 tests, 465 passed, 26 skipped, and the same three existing attachment-cleanup fixture errors in test_data_control/test_document_scope (string rows where dirname mappings are expected). No new full-suite failures. Actual installed native CLI guide: 37,979 characters; formal summary: 1,987 characters; both persisted SHA-256 hashes verified. This check did not start Chrome, call a model or access the business database. Context-token savings and live-case outcomes were not measured.
