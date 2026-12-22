# Boolean binding

Approved change: binding answers only whether the original scenario specifies a concrete record. Use JSON true/false. Keep ROW/TABLE scope independent so collection locking is preserved.

- [x] Replace enum bindings in the contract, allocation, SQL ownership checks and source-evidence validation. Remove the enum branches without backward compatibility.
- [x] Update the planner/SQL prompts, fixtures and README to use boolean binding and explicit scope.
- [x] Verify boolean strictness, table allocation exclusion, exact-ID evidence, conflict behavior and the offline suite. No real model/database/browser runs.

The new boolean contract and old-plan rejection regressions failed before implementation. Full offline suite: 562 tests, 540 passed and 22 skipped. Changed-file syntax and whitespace checks passed. Old binding enums remain only in rejection tests; existing plans require regeneration.
