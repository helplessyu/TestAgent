---
name: chat2db-cli
description: Inspect database metadata, case evidence and host-issued IDs.
metadata:
  version: "0.2.1-project.4"
  upstream-version: "0.2.1"
  upstream-source: "https://github.com/OtterMind/Chat2DB-CLI/tree/v0.2.1/skill"
---

# Project database exploration

No browser in database phase. Request NEED_BROWSER only for SQL counts/enums/thresholds missing after table inspection.
Use only the provided tools; no shell, installation, service switching or SQL execution.
Choose tables/operations yourself. Follow the caller's SQL and ownership contract.

## chat2db_cli(args)

- Tables: `["db","tables","--data-source-id","<id>","--database","<db>","--schema","public","--json"]`.
- Structure: same target options with `db table` and `--table <name>`. Inspect every SQL write target and required parents before submitting.
- Columns retain name/type/nullable. Omitted identity=NO, generated=NEVER; omitted default means no database default. Other omitted optional attributes are null. Explicit SQL defaults, lengths, precision and zero scale are retained. These are metadata, not business values.
- `foreign_keys` are declared; `logical_foreign_keys` are inferred candidates. `enum_values` are declared values; `observed_values` are samples, not exhaustive rules.
- Enriched mode adds up to two current-case samples. Both `--sample-column <column>` and `--sample-value <value>` filter by text equality. Basic mode has no enrichment/filters. Correct `UNKNOWN_SAMPLE_COLUMN` arguments; omission markers describe size limits, not business formats.
- `["board-list","--json"]`: supplied case user/project/board/list tuple.
- `["test-user","--json"]`: public test identity facts.
- `["reference-ids","<table>","--json"]`: at most five current-case rows; no additional options.
- `split-shared <doc> <table> <reason> --json` (group) or `revise-targets <doc> <json> <reason> --json`.
- Aux IDs: `allocate-ids <table> <1..1000> --json` (inspect first).

## api-probe

When database evidence is insufficient, consult `catalog` for operation fields (optional `resource=card/list`). Use only current-case IDs. Inline fields are observations. Use `observe(table,id)` for extra detail. Follow the phase rules for probe lifetime and row counts.

On `PROBE_UNCERTAIN`, stop ALL tool calls and immediately return a JSON object with `status` set to `FAIL` and the observed failure in `reason`. Never retry an uncertain write or invent unavailable formats.
