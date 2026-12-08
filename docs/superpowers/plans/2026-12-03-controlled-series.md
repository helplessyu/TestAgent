# Controlled generate_series

Approved: VALUES remains default. Permit only SELECT expressions FROM generate_series(1,N) AS g(i), 50<=N<=2000; total candidate <=5000 rows including VALUES. Use only required scenario quantity. No series for user_account/user_prefs/attachment. Expressions: existing constants, i, i::bigint, base+i, i*step, base+i*step; concatenation prefix||i[::text][||suffix], and i::text. No general SQL expressions, arbitrary functions or table sources. Integer literals classify int4/int8 by value; bare i is int4. Each arithmetic intermediate and endpoint must fit promoted type. Explicit id must be positive and unique, with nonzero slope.

Representative variable columns stay nonliteral for existing row_validator/scope checks. One representative validation per statement per validate_data_plan invocation; no cross-invocation cache. Series rows do not populate created_rows. Keep original compact SQL for database execution. Count actual generated rows in expectedSetupRows and preflight registry count. No database or underlying ownership checker changes.

- [x] Add failing parsing, overflow, injection, ownership/scope, row cap and HTTP-count regression tests.
- [x] Extend sql_policy.py using common row validation; synchronize direct_data.py request and README.
- [x] Run focused offline tests and no-model real database preflight/execute/cleanup; no paid model replay.

Verification: 108 offline tests run, 100 passed / 8 opt-in skipped. Separate no-model real PostgreSQL test passed: 1001 cards rolled back in preflight, inserted in formal setup, and fully reclaimed; 6 parent SELECT EXISTS calls over two validations. PostgreSQL int4 intermediate overflow matched rejection (22003). Independent review had no material findings; git diff --check passed. Database schema and case_data_queries.py unchanged. Summary: artifacts/sql-series-20261203/verification.json.
