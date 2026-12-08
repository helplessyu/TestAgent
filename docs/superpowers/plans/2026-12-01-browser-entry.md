# Agent-directed browser entry and explicit credentials

**Goal:** Prepare browser resources without logging in or navigating; let the testing Agent choose its entry, and fill an explicit case-owned account's password without switching browser identity.

**Approved scope:** Keep the scenario evaluation module and two Agents, existing database fixtures, UI preparation/execution tasks, their separate budgets, callbacks, capture and cleanup. Do not add NO_DATA_NEEDED or merge sessions here.

**Design:** `BrowserSession.start` acquires resources, creates the session descriptor/proxy and records PREPARED without Chrome commands. First permitted page command starts an anonymous browser and installs the owner cookie before navigation. A new `browser_session(mode, user_id?, use_new_password?)` tool explicitly requests anonymous/authenticated entry, with no additional navigation. Explicit login requests keep fresh-browser isolation. `fill_identity_secret(selector,user_id,field)` lazily prepares a guarded private secret and fills it without login, navigation or restart. CaseIdentity no longer changes environment identity or keeps an implicit current account. Host session feedback contains only browser startup, owner initialization and the last successful host-login account in this browser session; the Agent judges page/login results from observations.

**Constraints:** Preserve ownership/deleted-user/preferences/NULL-password checks, private stdin, owner-cookie-before-business-request, stop confirmation and both phase gates. Remove the old switch_identity tool and its runtime branches; adapt all live callers, fixtures and active documentation. Planning browser probes explicitly request their established login after the data Agent requests a page probe. Global and project AGENTS.md already contain all requested deletion-responsibility rules; do not duplicate them.

- [x] Add failing tests for resource-only startup, anonymous first navigation, explicit target password fill without browser/environment mutation, authenticated entry without board navigation and failed-switch isolation.
- [x] Refactor CaseIdentity, BrowserSession and browser command dispatch; remove old compound identity API.
- [x] Replace the OpenCode tool, prompts and handoff; migrate planning probe and regression/integration fixtures.
- [x] Run focused/full regressions, check removed references and perform a read-only review. Real-browser validation uses only self-created data with cleanup; no scenario batch/model call is required.

Work in the current checkout and preserve existing changes. Verification and deviations are recorded below.

## Verification and review

- Resource-only startup, explicit account credentials, failed browser stop, login failure, unchanged environment identity and fresh login sessions have regression coverage. Existing ownership/unknown-password/private-stdin checks were migrated, not bypassed.
- Review found and fixed three lazy-start lifecycle gaps, each reproduced before correction: evidence capture now initializes and tracks the browser; resource-only preparation FAIL records do not open Chrome; a separate initialization flag forces failed owner-cookie batches to be retried before page commands. Planning probes cannot proceed after incomplete initialization. Follow-up review found no remaining important issue.
- Real Chrome with a temporary local HTTP fixture passed: resource setup makes no requests; first page request includes the owner cookie; explicit-user password fill does not restart or submit; manual UI submission works; explicit host authentication gets a fresh browser; capture and shutdown succeed. No model or database used (`E2E_LOCAL_BROWSER=1`, `LocalBrowserEntryTests`).
- Actual 4gaBoards identity/browser integration was attempted but stopped at the initial Chat2DB connection with `NETWORK_ERROR (ConnectionRefusedError)`, before lease acquisition or business writes. It remains unverified until that service is available.
- Full offline suite: 443 tests, 415 passed, 25 skipped, 3 existing errors. Errors remain `DataControlTests.test_release_requires_verified_cleanup_before_unlock`, `DataControlTests.test_shared_case_cannot_close_the_document_data_control`, `CaseBoundaryTests.test_child_can_borrow_but_cannot_release_parent_lease`: attachment cleanup receives strings instead of row objects in those fixtures. The same three were present before this task. Details: `artifacts/browser-entry-validation/regression.json`.
- Final focused regression: 105 tests, 101 passed, 4 opt-in skipped. Active source/test/README search found no remaining old tool, `initial_url`, implicit identity-scope or old identity-record references. Python compilation and whitespace checks passed.
- Removed the old compound tool file, dispatch/permission/event branches, implicit current-account API and all active old-tool references. Retained only the historical removal note in this plan. The default-account wording was corrected in evaluator/browser/data prompts and row-validation feedback without changing the data-decision contract.
- Global `C:/Users/28436/.codex/AGENTS.md` and project `AGENTS.md` already contain every requested deletion-responsibility rule; no duplicate section added.

## User-directed removal

Removed host-maintained page-login state and the read-only command classification. No replacement login-state cache or inference was added. Page commands no longer rewrite lifecycle records based on inferred login changes. Prompts, handoff fixtures and README were updated. Regression first failed on the retained login-state field, then passed after removal; related suite: 105 tests, 101 passed, 4 opt-in skipped. Compilation and whitespace checks passed.

User then specified exactly three session-feedback fields: `browser_started`, `browser_initialized`, `host_login_user_id`. The account ID records a successful host login in the current browser session, survives page actions and filling another account's password, and resets only when a new browser session is created. Failed login does not set it. The separate fill-target cache was removed; fill receipts still identify the requested account. This is an operation record, not a claim about current page authentication.

Verification of the three-field contract: 107 related tests, 103 passed and 4 opt-in skipped; separately enabled real-Chrome local-fixture test passed. It confirms manual UI login leaves the host-login record empty and successful explicit host login sets it. Source search found no old fill-target cache, login invalidator or live-login state field; compilation and whitespace checks passed.
