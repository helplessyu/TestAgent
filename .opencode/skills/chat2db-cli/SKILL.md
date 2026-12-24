---
name: chat2db-cli
description: Inspect database metadata, case evidence and host-issued IDs.
metadata:
  version: "0.2.1-project.5"
  upstream-version: "0.2.1"
  upstream-source: "https://github.com/OtterMind/Chat2DB-CLI/tree/v0.2.1/skill"
---

# Project database exploration

No browser in database phase. Request NEED_BROWSER only for SQL counts/enums/thresholds missing after table inspection.
Use provided tools only. No shell, installation, service switching or SQL execution.
Follow the caller's SQL and ownership rules.

## chat2db_cli(args)

- Tables: `["db","tables","--data-source-id","<id>","--database","<db>","--schema","public","--json"]`.
- Reuse preloaded schemas. Use `db table` only for missing schemas or live samples, same options plus `--table <name>`.
- Column metadata includes name/type/nullable, explicit defaults, lengths, precision and zero scale. Omitted identity=NO, generated=NEVER, default=none, other optional fields=null.
- `foreign_keys` are declared; `logical_foreign_keys` are inferred candidates. `enum_values` are declared values; `observed_values` are samples, not exhaustive rules.
- Enriched mode adds up to two current-case samples. Both `--sample-column <column>` and `--sample-value <value>` filter by text equality. Basic mode has no enrichment/filters. Correct `UNKNOWN_SAMPLE_COLUMN` arguments; omission markers describe size limits, not business formats.
- `["board-list","--json"]`: supplied case user/project/board/list tuple.
- `["test-user","--json"]`: public test identity facts.
- `["reference-ids","<table>","--json"]`: at most five current-case rows; no additional options.
- `split-shared <doc> <table> <reason> --json` (group) or `revise-targets <doc> <json> <reason> --json`.
- After inspection batch auxiliary IDs with `["allocate-ids","{\"project\":1,\"board\":2}","--json"]` (1–1000 per table). Read `data[table].ids` or `reuse_parent`.

## api-probe

When database evidence is insufficient, consult `catalog` for operation fields (optional `resource=card/list`). Use only current-case IDs. Inline fields are observations. Use `observe(table,id)` for extra detail. Follow the phase rules for probe lifetime and row counts.

On `PROBE_UNCERTAIN`, stop ALL tool calls and immediately return a JSON object with `status` set to `FAIL` and the observed failure in `reason`. Never retry an uncertain write or invent unavailable formats.
