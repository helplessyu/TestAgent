# Table resources and target allocation

Approved flow: identify explicit objects; discover the database and allocate identifiers; generate and preflight paired SQL; compile UI/setup/cleanup read-write resources and analyze conflicts. Allocation does not decide conflicts or treat empty/populated states as explicit identities.

Scope: generic public-table resource declarations with the existing positive numeric `row_id` target protocol; retain application-specific login, SQL ownership and cleanup protections. No `scope:` hierarchy and no foreign-key root inference. Existing plans using board zones must be regenerated.

- [x] Read a lightweight catalog for the planner; validate table names and supported target keys, and allocate unused IDs without conflict analysis.
- [x] Preserve target state requirements for SQL preparation; replace business-specific zone compilation with table/row resources and metadata-backed unique/FK checks. Keep service validation consistent.
- [x] Replace obsolete tests/docs, verify the full offline suite, and inspect for removed code references. Do not run real preprocessing or change database schema/data.

Verification: the allocation and generic-table regressions failed before implementation. Final focused suite: 89 passed; full offline suite: 560 tests, 538 passed and 22 skipped. Generated SQL IDs now imply a table write instead of an inferred parent zone. Whitespace and syntax checks passed; no old zone resources or business-root compiler references remain in current code/tests/prompts/README. The superseded 2026-12-08 document-conflicts design was removed. Real database/model/browser integration was not run.
