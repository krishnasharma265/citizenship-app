# CitizenPath Canada | Product requirements

**Draft for owner review · 2026-12-18** · [Decisions](DECISIONS.md) · [Delivery gates](DEVELOPMENT_PLAN.md)

Canada is the sole market. The proposed first user is an adult preparing for the Canadian citizenship knowledge test who wants to study in short sessions, understand mistakes and locate the official next step. Editors and independent reviewers maintain the material. This is an independent educational product. No application submission, government affiliation, legal representation, official questions or promise of passing.

## Why this scope

The [Canadian comparison](research/competitors/CANADA_COMPETITORS.md) found conflicting advertised timers, existing bilingual resources and free alternatives. The [review sample](research/competitors/CUSTOMER_PAIN_POINTS.md) includes only three recent Canadian reports. Traceable explanations and predictable access are hypotheses worth testing. Demand and willingness to pay remain unknown.

## Proposed MVP acceptance contract

Assume a responsive same-origin browser, free access and an English pilot with a French-ready content model. Confirm launch languages and accessibility requirements before public release. Province and territory are optional study context, never proof of residence.

| ID | User outcome | Acceptance evidence |
|---|---|---|
| R1 | Browse before signing up | Guests can read published lessons and guidance and try a sample with feedback. No guest history. Missing language or withdrawn content is clearly unavailable. |
| R2 | Resume securely | A verified learner can sign in, recover access, choose language and region, resume on a second browser, sign out and request deletion. No immigration documents requested. |
| R3 | Study by topic | Open an approved lesson, complete it and revisit it. Repeated completion has one effect. Each published revision has source details, reviewer and reuse clearance. |
| R4 | Understand a mistake | Submit an option from the served question. Return the result, explanation, official reference and review date only after answering. Signed-in learners can revisit missed concepts. |
| R5 | Rehearse under timed conditions | Start only with an approved, current exam specification and sufficient distinct approved questions. Resume with the same order and deadline. Finalize once, count unanswered items as incorrect and show educational results. Never imply a government attempt or pass. |
| R6 | See progress | Display completed lessons, practice accuracy by topic, missed items and finalized mock history separately. Empty history is explicit. No prediction of eligibility or success. |
| R7 | Find the next step | Read a reviewed Canadian checklist with official links and review dates. For unsupported cases or stale content show an approved official referral or an unavailable message. No personalized decision. |
| R8 | Correct content safely | Separate author and reviewer. Record evidence and permission for each release. Rejection keeps a draft private. Withdrawal blocks new use and suppresses affected text in history. |
| R9 | Use the service accessibly | Keyboard-only completion, visible focus, labelled controls, screen-reader feedback and untimed practice. Test narrow screens, zoom, interruptions, expired sessions and network retries. |

## Proposed service objectives

For review, test 50 concurrent learners on representative Canadian study content. Target p95 server latency under 500 ms for ordinary content reads and under one second for answer saves. Measure authentication, provider delivery and bulk staff operations separately. Propose monthly learner API availability of 99.5%, recovery within four hours and at most 15 minutes of data loss. These are provisional design targets, not observed capacity or contractual guarantees. Validate hosting cost, backups and load before acceptance.

## Release criteria and measurement

Require all applicable R1–R9 scenarios before public MVP. A private lesson pilot may precede approval of the mock format. Keep unpublished questions and legal material inaccessible even in previews for learners. Use original or licensed content only. The [Canadian research](research/legal/CANADA.md) supplies leads, never executable thresholds. Record verification work in [legal gaps](research/legal/RESEARCH_GAPS.md).

Proposed evaluation over a fixed pilot cohort of verified learners with a full seven days of observation. Measure first practice submissions divided by cohort size using distinct learners, seven-day return on a later calendar day among starters, and finished mocks divided by started mocks with expiries shown separately. Also track unresolved correction age. Agree cohort timezone, consent, minimum group size and targets before collecting analytics. Do not infer actual exam outcomes.

## Deferred scope

Residency calculations, eligibility screening, paid access, reminders, AI tutoring, retrieval, adaptive study, native apps and full offline sync require separate approval. Keep official referral links accessible without payment. No other national pathways or multi-market platform work. See [module boundaries](architecture/MODULE_RESPONSIBILITIES.md).
