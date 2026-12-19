# HTTP contract and future API blueprint

Health, identity, Phase 4 content, Phase 5 practice, Phase 6 mock and Phase 7 progress routes below are implemented. The remaining MVP blueprint describes future features. FastAPI provides a reviewed OpenAPI contract with separate input, learner, reviewer and internal models. Base `/api/v1`, HTTPS, JSON, UTC timestamps with offsets, opaque IDs. No country selector. Reject unknown write fields. Every protected route requires an active verified account, a server session and object-level access checks. Cookie writes require origin and CSRF checks including anonymous authentication flows.

## Implemented identity protocol

Call GET /api/v1/auth/context, retain cookies and copy csrf_token into X-CSRF-Token. Include exact Origin matching CITIZENPATH_PUBLIC_ORIGIN on every identity mutation, including registration, login and refresh. Renew context after 15 minutes. Use JSON and send access JWTs only as Authorization Bearer credentials. Keep access tokens in memory. Refresh is a host-only HttpOnly SameSite Strict cookie, Secure with the __Host- prefix on HTTPS. Refresh once at a time. The server treats use of an older refresh token as compromise and revokes its session, including the newest token. An interrupted refresh may require login again.

| Operation relative to /api/v1 | Contract |
|---|---|
| POST /auth/resend | Email and registration password. Generic 202. Replaces pending links on a match. |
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

## Phase 5 practice

This contract supersedes the proposed standalone answer operation. All paths are relative to `/api/v1`. Both POSTs require the identity protocol's Origin, CSRF cookie and header. Send the access bearer on every authenticated request. Guests omit Authorization, retain the returned `guest_token` in memory and send it as `X-Practice-Token` on continuation and grading. Never combine credentials. Guest sessions expire two hours after creation.

| Method and path | Request and response |
|---|---|
| POST /practice/sessions | Required `locale` en or fr. Optional integer `length` 1–50, default 10. Optional stable keys `chapter`, `topic`, `concept` match one hierarchy path. Optional `difficulty` introductory, intermediate or advanced. Returns 201 with id, locale, length, completed, one-based position and question. Guest token appears only here. Each POST creates a fresh session. |
| GET /practice/sessions/{sid} | Same current view without token. Question contains immutable revision UUID as id, format, prompt and ordered options with id and label. A completed session omits question and position. |
| POST /practice/answers | Send a fresh UUID in `Idempotency-Key` and UUID fields `session_id`, `revision` and `choice` in JSON. Returns correct, correct_answer (id and label), explanation, verified_on, localized sources and completed. The final answer completes automatically. Use GET for the next question. |
| GET /me/practice | Bearer required. Newest first, 20 sessions per page. Optional offset 0–1000000. Each entry has id, started, completed_at, locale, length and results with revision, correct and answered. No answer keys or withdrawn text. |

Retry a lost grading response with identical credentials, key and body. The key belongs to the learner or guest session. Replays revalidate content and return the original turn's completion flag. The public sample endpoint cannot issue a gradable session.

HTTP 409 covers insufficient_questions (shorten the session or relax filters), unserved_revision, out_of_sequence, key_reused and answer_conflict. An unavailable pin or dependency returns 410 content_unavailable. Start a fresh session without silently substituting revisions. Missing or foreign sessions return 404. Invalid choices and malformed fields return 422. Authentication, origin and throttle failures use 401, 403 and 429 respectively.

## Phase 6 mock examinations

These operations supersede the earlier attempts proposal. All require a current verified bearer session. Use the identity Origin, cookie and CSRF headers on every write. Paths are relative to `/api/v1`. Region and client timestamps are unsupported.

| Request | Behaviour |
|---|---|
| GET /attempts | Authenticated overview. Returns server_time, specification (revision, count, duration_seconds, threshold, active languages and formats, or null if unavailable), items and nullable next_offset. Offset defaults to zero. Up to 20 owned entries, active first then newest. Each contains id, locale, started, deadline, finalized, state, percentage and passed. No prompts, choices, creation keys or explanations. |
| POST /attempts | Send `{"locale":"fr"}` or `{"locale":"en"}` with UUID Idempotency-Key. New attempts return 201, Location and ETag. Retrying the same key and locale returns 200 with the current owned view. Changing locale under that key returns 409. |
| GET /attempts/{aid} | Return state, version, locale, specification revision, UTC started, deadline and server_time. IN_PROGRESS supplies questions in fixed order with one-based position, id (revision), prompt, format, opaque options and saved choice or null. At deadline awaiting_finalization replaces questions until settlement. |
| PUT /attempts/{aid}/answers/{position} | Send `{"revision":"<question UUID>","choice":"<option UUID>"}` with the latest quoted If-Match, initially `"1"`. Replaces a saved answer. Returns version and ETag. Serialize saves and reload after a lost response. |
| POST /attempts/{aid}/submit | No body. Finalizes the last saved answers once. Optional quoted If-Match rejects stale manual submissions with 412 while active. An already terminal attempt returns its current authorized view. With timeout_only=true the server only finalizes after its own deadline and can return an active view if early. Reload after an uncertain response. |

Terminal responses include finalized and reason (manual or timeout). COMPLETED returns result with score, total, percentage, passed, correct, incorrect (includes unanswered), unanswered and seconds_taken. Authorized review pairs saved choices with correct answers, explanations and sources. Unsafe review is omitted. INVALIDATED has neither score nor review. When content_unavailable appears during resume, submit to settle the attempt.

Missing authentication returns 401, foreign attempts 404, closed or late saves 409, stale ETags 412, invalid choices or fields 422, missing If-Match 428 and throttling 429. An unavailable specification or insufficient approved mock inventory returns 503. No practice fallback.

## Phase 7 progress

All paths below use the `/api/v1` base. Authenticate with a verified active account. The actor supplies the learner ID. Unknown query fields, including learner selectors, are rejected. Successful reads return the effective start, end and timezone. Metric responses also include classification thresholds.

| Method and route | Response |
|---|---|
| GET /me/progress | Separate practice and mock sample counts, accuracy and change, examination pass rate and mean percentage, lesson events and current completion |
| GET /me/progress/chapters | Chapter keys, current flag, source-specific performance and current lesson completion |
| GET /me/progress/topics | Same measures per stable topic |
| GET /me/progress/concepts | Same measures per stable concept |
| GET /me/progress/weak-areas | Concept and evidence kind, classification, count, accuracy and change in percentage points |
| GET /me/progress/trends | Active Monday-start weeks with activity and performance by evidence kind |
| GET /me/progress/activity | Active local dates and source-specific summaries |
| GET /me/progress/streaks | Current, longest and active_days within the requested range |
| GET /me/progress/readiness | Study status, reasons, evidence volumes, mock passes, coverage and targets |
| GET /me/progress/examinations | Completed attempts newest first with attempt UUID, pinned specification revision, timestamp, pass flag and percentage |
| GET /me/missed | Distinct previously missed practice identities, current revision ID, localized prompt and opaque choices, sorted by stable key |
| PUT /me/completions/{revision} | UUID from revision_id on GET /lessons/{key}. Require Origin and CSRF credentials. Empty body. First completion and retries return 204 while current. Unknown or unavailable revisions return 404. |

Use ISO dates `start` and `end` inclusive, IANA `timezone` (default UTC), and `locale=en` or `fr` for missed prompts. End defaults to the learner-local current day and cannot be future or before 2000. Start defaults to 89 days before end. Maximum 366 dates. Lists accept `offset` 0–1000000 and `limit` 1–100 (default 25). Responses include items and nullable next_offset. Grouped lists also include total. Example request is `GET /api/v1/me/progress/topics?start=2026-12-01&end=2026-12-18&timezone=America%2FVancouver&limit=10`.

A miss means at least one incorrect practice submission in the window. A later correct answer does not remove it. Only a current safe practice revision may be displayed. There is no standalone grading privilege. Use a practice session to answer. See [definitions](architecture/PROGRESS_ENGINE.md). Invalid filters return 422, missing authentication 401 and throttling 429.

## Phase 8B learner identity

POST `/api/v1/auth/resend` accepts exactly email and password (12–256 characters). The same signed context, exact Origin and network/account limits as registration apply. Validly shaped requests receive generic 202 for unknown, active and ineligible accounts or incorrect credentials. A matching pending account replaces outstanding verification and recovery actions with a new verification notice in its stored language. Invalid context returns 403, invalid input 422 and throttling 429.

The [native client](MOBILE_AUTHENTICATION.md) uses the existing browser endpoints. Login and refresh keep refresh secrets exclusively in Set-Cookie. HTTP development uses cp_csrf and cp_refresh. HTTPS uses __Host-cp_csrf and __Host-cp_refresh with Secure. Both require HttpOnly, Path=/ and SameSite=Strict. Each native write obtains a fresh context. DELETE /auth/session revokes the bearer session with Origin and CSRF. No CORS or client-header exception applies.

## Phase 8G native account and guidance usage

The existing identity and public content routes support this interface without a server contract change. Protected reads and writes use the active bearer. Every write uses the signed context and exact Origin. All paths are relative to `/api/v1`.

| Mobile action | Wire behaviour |
|---|---|
| Account and summary | GET /me returns id, status, locale, nullable region and version. Reuse the home summary from GET /me/progress and /me/progress/streaks. Account email, name and photo are unavailable. |
| Edit | PATCH /me with locale and region, including explicit null to clear region. Send the quoted version as If-Match. Reload after 412. Device appearance and app language overrides stay local. |
| Session management | GET /auth/sessions returns an array of id and created. DELETE /auth/sessions/{sid} revokes an owned session. The listed-session action makes individual requests, with the current session last. No atomic bulk route, device details or last-used timestamps exist. DELETE /auth/session remains the normal logout operation. |
| Recovery | POST /auth/recovery uses the entered email. POST /auth/reset accepts the emailed token and new password through the existing access flow. No direct password change operation exists. |
| Deletion | DELETE /me sends password and optional six-digit otp. Only HTTP 202 confirms acceptance. A 401 can indicate invalid proof or a revoked bearer. Check the session via GET /me without replaying the delete. Erasure is asynchronous. |
| Public roadmap | GET /guidance with locale and offset, 50 per page in server order. GET /guidance/{key} with locale returns key, revision, title, review_due, disclaimer, sources and ordered steps. Each step contains instruction, checklist strings and handoff URL. Resolve every source via GET /references/{key} with revision and locale. Missing or replaced pins require returning to the current list. |

No document uploads, checklist persistence, policy approval status, personalized eligibility, support tickets or app-specific legal documents are supplied by these routes.
