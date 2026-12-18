# Module contracts

Each row owns its writes, policy and public operations. Outbound calls are an allowlist. The entry point passes trusted actor context after authentication. A public read still checks publication and access policy. The composition root handles multi-feature workflows such as erasure. No reverse calls from a dependency.

| Package | Responsibility and public contract | Allowed outgoing feature calls | Phase |
|---|---|---|---|
| users | Create account identity, profile, locale, region and lifecycle state. No credentials. | None | MVP |
| authentication | Credential checks, verification, recovery, sessions, staff factors and capability grants. Issues actor context. | users, notifications | MVP |
| legal_content | Source register in production, reviewed evidence revisions, permissions, effective windows, withdrawal and reference resolution. No personalized advice. | None | MVP |
| citizenship_guidance | Ordered public checklist, editorial releases and official handoff. | legal_content | MVP |
| learning | Lesson revisions, concept sequence, publication and lesson completion command. | legal_content, progress | MVP |
| questions | Question bank, answer keys, approved selection, practice grading, scoped mock grading and explanations. Never serves practice from an active mock-only pool. | legal_content, progress | MVP |
| examinations | Approved mock specifications, immutable selection, deadlines, answer changes and final scores. | questions, legal_content, progress | MVP |
| progress | Record idempotent observations, aggregate by topic, list missed item IDs and history. No editing scores. | None | MVP |
| notifications | Transactional verification and recovery delivery intents, templates and delivery status. Provider calls through adapter. | None | MVP |
| administration | Staff workflow, release decisions, audit and reasoned withdrawal through owner commands. No direct writes to another feature. | authentication, legal_content, learning, questions, examinations, citizenship_guidance | MVP |
| residency | Validate dated intervals, detect gaps and overlaps and calculate explainable estimates only under approved policy. | legal_content | Deferred |
| eligibility | Combine reviewed pathway requirements with declared facts and optional presence estimate. Return uncertainty and referrals. | residency, legal_content, citizenship_guidance | Deferred |
| payments | Product offers, provider attempts, refunds, reconciliation and entitlement ledger. | users | Deferred |

```mermaid
flowchart TD
  Admin[Administration] --> Auth[Authentication]
  Auth --> Users
  Auth --> Notifications
  Admin --> Learning
  Admin --> Questions
  Admin --> Exams[Examinations]
  Admin --> Guidance[Citizenship guidance]
  Admin --> Legal[Legal content]
  Exams --> Questions
  Exams --> Legal
  Exams --> Progress
  Learning --> Progress
  Learning --> Legal
  Questions --> Progress
  Questions --> Legal
  Guidance --> Legal
  Eligibility -.-> Residency
  Eligibility -.-> Guidance
  Eligibility -.-> Legal
  Residency -.-> Legal
  Payments -.-> Users
```

Dashed calls are deferred. Progress receives only learner, immutable event ID, concept, revision, timestamp and outcome needed for the relevant observation. It never retrieves answer keys. Questions can resolve authorized missed IDs to currently visible items. Mock grading uses a pure questions query without generating practice observations.

The trusted staff entry point checks capability and invokes administration. The owning module independently validates state and reviewer separation, with audit append in the same transaction. No generic administrative SQL endpoint. For future paid services the entry use case may bind an entitlement check through a narrow port after approval. No MVP paywall.

[Flows](SYSTEM_FLOWS.md) · [Data ownership](../DATABASE_DESIGN.md)
