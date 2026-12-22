# Browser prompt consolidation

Goal: move stage-four browser instructions into `prompts/*.txt` without changing execution behavior.

The user approved extracting common, preparation and execution instructions, moving the existing core guide, and leaving permissions, budgets, counters and validation in Python. Runtime case data remains JSON appended by Python; no template framework is needed.

- [x] Move the three long instruction strings verbatim into `browser_common.txt`, `browser_preparation.txt` and `browser_execution.txt`.
- [x] Move the core guide to `browser_core_guide.txt`; update loading, hash verification and the existing tamper test. Remove the old file.
- [x] Document the files in README, verify extracted text equality, run existing browser tests and the offline suite, and check obsolete references and whitespace.

Validation focus: phase handoff, core-guide tamper rejection, original instructions and runtime data preserved, no live model/browser/database calls.

Results: verbatim extraction verified; 73 browser tests passed; offline suite ran 553 tests, with 531 passed and 22 skipped. The updated guide-tamper test failed before migration and passed afterward. No obsolete guide references remain in code or tests. Whitespace checks passed for this change; whole-workspace checking also found existing trailing whitespace in `prompts/scenario_plan.txt`, outside this migration.
