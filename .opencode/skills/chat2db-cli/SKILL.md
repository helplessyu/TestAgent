---
name: chat2db-cli
description: Inspect this project's configured database through chat2db_cli and obtain case-owned format evidence through api-probe.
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

## api-probe

When database evidence is insufficient, optionally query `catalog` (with `resource=card/list` for one resource, or omit it for all), then choose normal create/update/delete operations. Parameter rejections include valid JSON examples. Inline new-record format fields are actual observations; use `observe(table,id)` only for additional detail. Account for probe records in scenario counts and preserve fixtures needed by the test.

On `PROBE_UNCERTAIN`, stop ALL tool calls and immediately return `{"status":"FAIL","reason":"specific probe failure"}`. Never retry an uncertain write or invent unavailable formats.
