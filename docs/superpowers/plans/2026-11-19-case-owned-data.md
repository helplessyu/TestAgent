# Case-owned business data implementation plan

> **For agentic workers:** Use superpowers:executing-plans to implement this approved plan inline. Steps use checkbox syntax for tracking.

**Goal:** Every mutable business dependency used by a case is created for, and owned by, that case.

**Architecture:** Keep the existing INSERT planner, document scheduler, and Data Control cleanup. Restrict reference probes and foreign-key writes to the current creator; create the default browser actor inside the case sandbox, with private credentials restored after cleanup.

**Tech Stack:** Python/unittest, PostgreSQL trigger registry, existing Chat2DB and agent-browser adapters.

**Spec:** User-approved design in this chat: create all required business data, reference only case-created rows, do not introduce a dependency-planning system.

## Global constraints

- Preserve existing unrelated edits, scheduler behavior, and cleanup safety.
- No paid model calls during verification.
- No blanket exemption for user-account foreign keys.
- No persisted browser credentials in public artifacts.
- Creation under test remains a browser action; prepare only its prerequisites.
- Metadata without declared foreign keys cannot guarantee detection of implicit business relationships; retain explicit refusal when verification is unavailable.

## Review focus

- Old or other-case references must fail even inside the same document or project.
- Default actor creation and login must not depend on the stable worker as a business parent.
- Login failure, lost setup response, and actor deletion must still permit owned-resource cleanup.
- Schema probes must remain usable while reference rows are restricted.
- Secrets must remain private across identity switches, errors, and reports.

## Task 1: Restrict probes and SQL references

Files: tools/direct_environment.py, tools/chat2db_cli.py, tools/opencode_sql.py, tools/direct_data.py, related tests.

- [x] Write failing tests for creator-scoped reference samples and rejecting old/other-case SQL parents.
- [x] Pass the RunContext to read-only probes and the row validator; use the existing ownership registry and real schema constraints.
- [x] Update planner instructions to create missing dependencies in ordered INSERTs.
- [x] Run targeted unittest modules and confirm results.

## Task 2: Case-owned default browser actor

Files: adapters/fourgaboards/sandbox.py, adapters/fourgaboards/identity.py, tools/browser_session.py, tools/opencode_browser.py, related tests. The stage④ generic entry is runtime/leased_browser.py; the application implementation is adapters/fourgaboards/browser.py.

- [x] Write failing tests for independent actors, credential privacy, and restoration after setup failure/cleanup.
- [x] Create the default user and preferences before sandbox business rows; bind all business relationships to it.
- [x] Make browser and identity tools use only owned users, including the default actor; keep credentials in host memory.
- [x] Preserve role semantics and cleanup order; no unconditional administrator elevation.
- [x] Run sandbox, identity, browser, and workflow tests.

## Task 3: Enforce database ownership and verify integration

Files: tools/data_control.sql, tools/install_data_control.py, tests/test_case_data_lifecycle.py, integration tests, README.md.

- [x] Write live regression assertions for old-user and other-case FK references, owned generic FK inserts/updates, and cleanup.
- [x] Remove the user-FK exemption, bump the case-data policy version, and update installation checks.
- [x] With no active runs, install the checked-in policy and run deterministic database/API/browser checks without models.
- [x] Run the full relevant suite, review the changes, and document limitations and evidence.

## Execution ledger

- Ruling: Reuse the supplied checkout and do not commit — the current implementation is largely untracked, and moving/resetting it would lose the authorized working state. Git integration is outside this request.
- Approved scope: the user's preceding five-part implementation proposal; no additional design approval is required.
- Task 1: complete.
- Task 2: complete.
- Task 3: complete.

- Verification: 277 default tests (266 passed, 11 opt-in skipped); 10 enabled live DB/API/browser/Windows-process checks passed, no model calls. Evidence: `.runs/case-owned-verification.json`.
- Ruling: Use a distinct actor-UUID email namespace and a separate target ID candidate — the existing target template otherwise collided with the newly introduced default actor.
- Ruling: Known bigint audit *_by_id columns without physical FKs use the same user ownership check; self-row references are allowed for newly created root users. Arbitrary unmodeled business links remain unsupported, as approved.
- Review: requesting-code-review subagent found the non-public FK namespace bypass; final SQL rejects namespace before self-reference handling. A live temporary-table regression now covers it. No remaining Critical/Important review findings.
- No commits, branch movement, or unrelated workspace changes.

## Follow-up: discover dependencies before generating writes

The user clarified that ownership rejection is only a fallback. The planner must identify and create missing prerequisites before attempting INSERTs. Keep the existing ordered SQL candidate rather than introducing a separate planning system.

- [x] Add a failing test that schema probes expose generic foreign-key parents and creation guidance without issuing writes.
- [x] Include structured foreign keys and the create-missing-parents rule in case-scoped db-table results.
- [x] Require the SQL planner to inspect necessary parent tables and return one complete parent-before-child candidate.
- [x] Verify unit and live metadata checks; no model calls.

Follow-up verification: 278 default tests (267 passed, 11 skipped) and two enabled live ownership/schema checks passed. Logs: `.runs/case-owned-prerequisites-full.log` and `.runs/case-owned-prerequisites-live.log`. This proves metadata and instructions are supplied before SQL generation, not a guarantee of every future model decision; paid model-driven scenarios were not rerun.


### 2026-11-19：统一 Data Control 归属和清理

- 删除逐行业务 UUID 标记校验、归属列交集、UUID DELETE 解析、关系表免标记白名单、UUID 全库文本扫描，以及清理失败后执行模型 DELETE 的回退。
- 全表使用 registry 的文档 owner + 用例 creator + 行主键定位。保留 INSERT 子集、真实外键同用例校验、冻结 SQL 及用例归属行数校验。
- teardownSql 保留接口格式，仅允许宿主给定的本用例 DataControl 调用；实际回收由宿主执行。临时账号指纹仍用于避免唯一键冲突，不用于归属或清理。
- 新增本地无模型验证：不带 UUID 的 label/card_label 创建成功，标签改名后摘要变化，宿主清理核验已登记行。日志：`.runs/data_control-only-live.log`。
