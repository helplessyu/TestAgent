# Remove Chat2DB AI branches

User authorized removing the independent Chat2DB AI path completely before discussing OpenCode autonomy.

Scope: remove the SQL-generator selector and fallback, Chat2DB plan generation/repair/SSE/AI execution, model forwarding transport, AI-only config and prompt, and their tests/documentation. Keep Chat2DB connection/authentication and direct database HTTP APIs used by OpenCode tools and Data Control. Keep the current OpenCode agent, permissions and lifecycle unchanged. Subsequent generic schema work removes host-authored business JSON.

Implementation: make generator injection mandatory in DirectDataAgent; build OpenCodeSQLGenerator unconditionally; reduce Chat2DBClient to its database HTTP connection adapter; remove unreachable data-context fallback. Remove deprecated config keys from .env.example and local .env without exposing credentials. Update dependent fixtures and examples, leaving historical reports untouched.

Validation: regression for retired CLI option, unconditional OpenCode assembly and database-only Chat2DB connection; affected tests followed by one full offline suite. No paid model calls or business writes.

## Completed

- Removed the selector, native AI planner/repair/execution, assessment forwarding, AI-only configuration/prompt and unreachable context/SSE code. Updated affected fixtures and documentation; historical reports remain readable.
- Full offline regression: 316 tests, OK, 14 opt-in tests skipped. New regressions verify the retired option is rejected, assembly selects OpenCode, and the database adapter exposes no AI methods.
- Actual Chat2DB database HTTP `SELECT 1` passed. No model calls or business writes.
- Independent review found no important production issues; stale README descriptions identified in review were corrected. Production syntax and retired-route/config audit passed.
