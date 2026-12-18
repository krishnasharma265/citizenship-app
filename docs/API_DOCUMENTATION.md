# HTTP contract and future API blueprint

Health, identity and the Phase 4 content routes below are implemented. The remaining MVP blueprint describes future features. FastAPI provides a reviewed OpenAPI contract with separate input, learner, reviewer and internal models. Base `/api/v1`, HTTPS, JSON, UTC timestamps with offsets, opaque IDs. No country selector. Reject unknown write fields. Every protected route requires an active verified account, a server session and object-level access checks. Cookie writes require origin and CSRF checks including anonymous authentication flows.

## Implemented identity protocol

Call GET /api/v1/auth/context, retain cookies and copy csrf_token into X-CSRF-Token. Include exact Origin matching CITIZENPATH_PUBLIC_ORIGIN on every identity mutation, including registration, login and refresh. Renew context after 15 minutes. Use JSON and send access JWTs only as Authorization Bearer credentials. Keep access tokens in memory. Refresh is a host-only HttpOnly SameSite Strict cookie, Secure with the __Host- prefix on HTTPS. Refresh once at a time. The server treats use of an older refresh token as compromise and revokes its session, including the newest token. An interrupted refresh may require login again.

| Operation relative to /api/v1 | Contract |
|---|---|
| POST /auth/register | email, password (12–256 characters), optional locale en or fr. Generic 202 even on duplicate. |
| POST /auth/recovery | email. Generic 202. Supersedes earlier actions. A pending mailbox owner can reset and activate with a new password. |
| POST /auth/verify | token. 204 for valid pending account, single use. |
| POST /auth/reset | token and password. 204. Revokes all existing sessions. |
| POST /auth/session | email and password, six-digit otp for staff. Returns access_token, token_type and expires_in plus the cookie. |
| POST /auth/refresh | No body. Requires refresh cookie and CSRF context. Same response shape as login. |
| GET /auth/sessions | Bearer. Active session IDs and creation times. |
| DELETE /auth/sessions/{sid} | Bearer. Revoke owned session only, 204 even on unknown ID. |
| DELETE /auth/session | Bearer. Revoke current session and clear refresh cookie. |
| GET /me | Bearer. Returns id, locale, optional region, status and version with quoted ETag. |
| PATCH /me | Bearer and If-Match. Supply locale and/or two-letter Canadian region code. Null region clears it. Missing version returns 428 and stale version 412. |
| DELETE /me | Bearer plus password and applicable otp in body. 202 marks closing, cancels outstanding tokens and delivery, revokes sessions and queues erasure. |

Mail carries a fragment token for /verify or /reset on the configured origin. A future frontend must read and remove the fragment, obtain CSRF context and submit the corresponding JSON body. No browser pages ship with this phase. GET requests never consume email tokens. Errors are intentionally generic. HTTP 401 covers invalid credentials, expired actions, reuse and inactive accounts. CSRF and authorization failures use 403. Invalid fields use 422. Throttling uses 429.

## MVP blueprint and future endpoints

Paths relative to the base. Braces denote one validated path segment. Staff operations use an explicit resource allowlist. Public reads return reviewed content only.

| Method and path | Caller and owner | Inputs and successful outcome |
|---|---|---|
| GET /auth/context | Public · authentication | Issue a signed CSRF token and matching host-only cookie. |
| POST /auth/register, /auth/recovery | Public · authentication | Email and password for registration, email only for recovery. Generic 202. |
| POST /auth/verify, /auth/reset | Token holder · authentication | One-use token in body, password for reset. 204. |
| POST /auth/session, DELETE /auth/session | Public login or session holder · authentication | Login returns bearer access token and refresh cookie, 200. Logout revokes the authenticated session, 204. |
| GET /me, PATCH /me | Learner · users | Own profile and version. Allow locale and region changes only. |
| DELETE /me | Password confirmation and applicable TOTP · account workflow | Queue deletion and invalidate access, 202. |
| GET /lessons, /lessons/{id} | Public · learning | Filter by locale, concept and optional region. Return revision, content and sources. |
| PUT /me/completions/{lesson_revision_id} | Learner · learning | Record once, 204. |
| GET /practice/items | Public sample or learner · questions | Filter topic and locale. Return active practice revision, prompt and opaque choices, no key. |
| POST /practice/answers | Guest sample or learner · questions | Revision ID and choice ID. Return correctness, explanation and references. Persist only for signed-in learner. |
| GET /me/missed | Learner · questions | Resolve missed practice IDs from progress to safe revisions. |
| POST /attempts | Learner · examinations | Locale and optional region. 201 with Location, attempt ID, ordered prompts, version, server time and deadline. |
| GET /attempts/{id} | Owner · examinations | Resume saved choices or view terminal outcome and permitted explanations. |
| PUT /attempts/{id}/answers/{position} | Owner · examinations | Choice ID and If-Match. Return updated version. |
| POST /attempts/{id}/submit | Owner · examinations | Finalize saved answers and return outcome. Duplicate returns same result. |
| GET /me/progress | Learner · progress | Separate lesson, practice and mock summaries with history cursor. |
| GET /guidance, /guidance/{id} | Public · citizenship_guidance | Localized checklist and official references. |
| GET /references/{id} | Public · legal_content | Published authority, URL, locator and review metadata only. |
| POST /admin/{kind}/drafts | Editor · administration | Typed body by resource, evidence and rights record. Return draft ID and version, 201. |
| GET /admin/{kind}/{id} | Authorized editor or reviewer · administration | Scoped content and review metadata. |
| POST /admin/{kind}/{id}/actions | Staff · administration | Submit, approve, reject or withdraw with reason, expected version and separate approval authority. Return new state. |
| GET /admin/audit | Auditor · administration | Cursor-based redacted audit entries. |

The proposed generic admin routes above are superseded by the Phase 4 content contract below. Evidence creation may register a source. Correct a draft by creating a successor. Delivery workers and internal grading have no public routes. Operational `/health/live` and `/health/ready` are private and reveal no diagnostics.

## Contract semantics

- Use `Idempotency-Key` for attempt creation, signed-in practice submissions and staff creates/actions. Scope to actor and operation, compare body hash, replay the same resource after rechecking permissions. Proposed retry window 24 hours. Different body with same key returns 409. Repeated completion, submit and pending deletion have stable effects independent of retry keys.
- Return strong ETag values for versioned resources. Require If-Match on profile updates, saved answers and staff transitions. Missing precondition returns 428, stale version 412. Reload before retry. Serialize submit with saves. Clients wait for acknowledged saves before submit.
- Use opaque cursors bound to filters and stable timestamp plus ID ordering. Proposed limit 20, maximum 100. Use explicit locale with no silent fallback. Version breaking changes under a new major path. Responses containing personal data, active questions or mutable evidence use no-store.
- Errors contain stable code, safe message, request ID and optional field names. 401 missing authentication, 403 insufficient role, 404 hidden or unknown object, 409 expired attempt or invalid transition, 422 invalid input, 429 throttled with Retry-After, 503 unavailable content pool or dependency. Never echo sensitive values.

Example after a late save, HTTP 409

```json
{"code":"attempt_closed","message":"Time has ended. Submit your saved answers.","request_id":"req_example"}
```

No MVP residency, eligibility, payment, webhook or AI endpoints. Future assessment responses must distinguish unsupported, insufficient information and reviewed estimates. Future webhooks require provider verification outside browser session middleware. See [security](SECURITY.md).

## Phase 4 content contract

Use these concrete routes instead of the corresponding proposal rows. All paths are relative to /api/v1. Public content reads use locale=en or locale=fr, default en. No language fallback. Lists contain current approved material only. Unavailable detail requests return 404. Content responses inherit no-store and request correlation.

| Route | Access and response |
|---|---|
| GET /references/{key}?revision=1 | Public exact revision. Title, authority, locator, URL, legal reference, review and effective metadata. |
| GET /learning/{kind} | Public chapter, topic or concept, singular. Optional parent key for topic or concept. Returns title, position, pinned relationships and sources. |
| GET /lessons and /lessons/{key} | Public current lesson summaries with localized body, topic, concepts and source pins. |
| GET /guidance and /guidance/{key} | Public localized roadmap, disclaimer and ordered checklist steps with official handoff URLs. |
| GET /practice/items | Public prompt selection only. Optional concept and limit 1–50, default 10. Always practice. No client pool override. |
| POST /admin/content/import | Editor. Bundle version 1. Optional dry_run=true. HTTP 200 returns per-item key, revision, id and created or unchanged indicator. |
| GET /admin/content/{identity} | Editor or reviewer. UUID identifies a frozen snapshot. Includes confidential document, workflow version, author, reviewer and state. |
| POST /admin/content/{identity}/actions | Author submits. Independent reviewer approves or rejects. Reviewer withdraws. Send action, version and reason code in JSON. Returns state and next version. |
| GET /admin/audit | Auditor only. Up to 100 decisions in ascending ID order. Pass after with last ID, default zero. |

Lists for curriculum and guidance use offset and a 50-item page ordered by position then key. Lessons and guidance accept related for a direct pinned dependency key. Resolve returned source pins through the references endpoint. An item has its own decision state even when a dependency prevents public display.

The public question shape contains only id, format, prompt and options. Each option has an opaque id and localized label. Mock selection is an internal contract only. No public answers, hints, grades, attempts, history or scoring operations. Legal rules have no public assessment endpoint.

Staff authentication uses the existing bearer and capability checks. Writes also require matching Origin and CSRF token and cookie. HTTP 401/403 indicate authentication or authorization failure, 409 conflicts include unavailable dependencies, missing verification or rights and changed revision payloads, 412 signals stale version and 422 indicates input or reference failure. Use the CLI to report local schema errors by field. See [authoring guide](CONTENT_AUTHORING_GUIDE.md).
