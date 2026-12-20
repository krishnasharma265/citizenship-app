# Administration access · Phases 9A–9G

FastAPI resolves the bearer against current account, credential and session state on each protected request. A valid learner session cannot enter the staff workspace. The browser does not decode a role from JWT claims. GET /api/v1/admin/me returns a server-selected projection of Actor.permits. A permission enables a link and its matching route. Direct navigation without it renders access denied. No frontend check grants API authority.

| Role | Staff grant | Workspace |
|---|---|---|
| editor | content:write | Authoring, bulk imports, legal registry, inventories and read-only Review |
| reviewer | content:approve | Learning content, legal registry, inventories and Review decisions |
| auditor | audit:read | Audit |
| administrator | accounts:manage and analytics:read | Users, Analytics and operational summary |
| learner | None | No staff access |

All supported staff retain sessions:manage for their own sessions. Editorial permissions remain separate. The author cannot approve their own revision. The server continues to enforce all rights, source, currency, dependency, version and publication gates. Public registration cannot set a role. No superuser role exists.

## Browser protocol

1. Acquire the same-origin Web Lock before context and mutation calls. Obtain a fresh signed context from GET auth/context. Send its value in X-CSRF-Token with the matching HttpOnly cookie. The browser supplies Origin. The server requires exact origin and unexpired signatures.
2. POST auth/session accepts email, password and current six-digit TOTP. POST auth/refresh uses only the rotating HttpOnly cookie. Each successful exchange requires a new admin/me check. A denied learner is signed out.
3. Keep the bearer in session-controller memory. A shared in-flight promise coalesces concurrent unauthorized reads. A late response can use an already rotated bearer. Validate the same session before one read retry. Reject stale results after a reset. Other tabs serialize cookie writes and receive invalidation messages without credentials.
4. DELETE auth/session revokes the current session. Clear the query cache and memory on exit. A failed logout sets a non-secret restoration block and shows a warning. Clear site cookies and arrange server revocation if the request could not be confirmed. Clearing local data alone cannot revoke a server session.

## Private enrollment for local development only

Use [local setup](../../admin/README.md) and the [operator helper](../../backend/tools/provision_admin.py) from a trusted private terminal. The helper creates a fresh synthetic example.org identity. It never takes an existing email or changes an existing role. It checks loopback, the explicit cp_admin_dev or cp_admin_test database, local origin, non-production settings, non-SMTP mail and configured keys. Use a database account restricted to the isolated database. Database names alone do not establish trust.

Choose one of editor, reviewer or auditor per invocation. Use different accounts for author and reviewer. Learner fixtures are testing-only. The helper hashes a random password with the existing Argon2 implementation and encrypts a fresh TOTP seed using the existing envelope key. It writes a new mode-0600 file outside the repository. Protect the parent directory with mode 0700. No credentials are printed. In private, import the seed into a trusted authenticator and transfer the password to a password manager. Delete the enrollment file after transfer. Never paste these values into logs, tickets, shell arguments, screenshots or Vite variables. Discard the isolated database after use. This helper is not a production onboarding or recovery process.

## Phase 9B learning permissions

Both editors and reviewers can inspect learning history and source references. Only editors can import. The UI offers submission on the author's latest draft. The existing server enforces authorship, state and expected version. Only reviewers may withdraw published revisions. Withdrawal is the supported archival operation and never removes evidence. Independent approval and rejection remain in the existing backend workflow. Learners and auditors cannot use the learning index. Signed mutations are never queued for later delivery or automatically replayed after a refresh.
