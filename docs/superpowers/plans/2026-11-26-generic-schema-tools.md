# Generic Schema Tools Implementation Plan

Historical scope: the subsequent `2026-11-26-remove-schema-preload.md` plan removes the fixed schema preload retained during this step.

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Enhance the general db table tool and remove host-authored activity data completely.

**Architecture:** Keep existing SQL planning, preloading, execution and cleanup. Enriched table inspection exposes physical FKs, inferred candidates with evidence, database enums, CHECK definitions and at most two current-case rows. An optional column/value filter supports further sampling. Basic mode omits enrichment for comparisons. All business SQL comes from the model.

**Tech Stack:** Python unittest, PostgreSQL catalog queries, existing Chat2DB HTTP bridge and OpenCode tool.

**Spec:** User decisions in this chat: no historical business reads; no new action.data contract or validator; delete the table-specific module and all its integrations; no additional sample masking; preserve ambiguous relationship candidates and distinguish observed values from allowed values.

## Global Constraints

- Do not change business table columns, constraints, indexes or triggers.
- Samples require both document lease and current-case ownership, active resource registration and declared resource ranges.
- No context means no row sampling; no current-case rows means an empty sample.
- Keep existing credential protections; do not introduce business-value masking.
- Do not change fixed schema preload, repair lifecycle or sandbox in this task.

## Review Focus

- Unknown tables/columns and quoted filter values cannot escape the read-only scoped query.
- Native enum labels are metadata; sampled values do not imply allowed values. CHECK expressions remain explicit definitions rather than guessed enums.
- Ambiguous inferred relations stay candidates; physical FKs remain distinct.
- JSON samples retain their nested structure and bigint identifiers retain precision.
- Ordinary SQL containing JSON passes unchanged without table-specific generation or inspection.

### Task 1: General schema enrichment

- [x] Add failing tests for enriched/basic table output, inferred ambiguity, enum metadata, empty samples and generic column/value filtering.
- [x] Add tests for document/case/range ownership and safe SQL quoting, with no-context sampling issuing no query.
- [x] Implement catalog enums, logical relationship evidence and bounded owned-row samples; expose basic/enriched via CHAT2DB_SCHEMA_MODE and sample filters via db table options.
- [x] Run affected unittest files and update the tool description and README.

### Task 2: Remove activity special cases

- [x] Add regression proving model-written JSON INSERTs are parsed, validated, frozen and executed unchanged.
- [x] Delete the activity generator module and its template tests/documentation; remove its parameter parsing, prompt instructions and SQL-policy branch.
- [x] Update OpenCode tests to require normal nonempty setupSql for every table.
- [x] Run affected tests, then the full offline unittest suite; inspect remaining references and diff.

No automatic commit: the checkout already contains extensive unrelated uncommitted work. No paid model calls or business writes are needed for offline verification.

## Verification

- Full offline suite: 317 tests, OK, 14 opt-in tests skipped. Run with loopback access and a canonical system temporary directory. Initial sandbox run had four socket-related errors and one temporary-path alias assertion failure; the identical code passed after correcting the test environment.
- Actual Chat2DB read-only enriched action-table probe: 18 columns, 3 physical FKs, 8 inferred relation groups, no native enum columns, zero samples for a fresh unregistered case. No business writes or model calls.
- Targeted independent review found no important issues. Retired activity imports/prompts/handlers scan and scoped git diff whitespace check passed.
- Project-wide AGENTS.md retains deletion rules and now explicitly requires decoupling when changes grow.
