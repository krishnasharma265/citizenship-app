# Canada content model · Phase 4

[Authoring](../CONTENT_AUTHORING_GUIDE.md) · [HTTP access](../API_DOCUMENTATION.md) · [Persistence](../DATABASE_DESIGN.md)

## Revision boundary

A stable external key identifies one Canadian resource across imports. A positive consecutive revision identifies one immutable bilingual document. A separate UUID identifies that revision in the database. Publication version is an optimistic concurrency counter, independent of the revision number. Both languages, options, sources and explanations are reviewed together. There is no translation fallback.

```mermaid
erDiagram
    PUBLICATION_IDENTITY ||--|{ PUBLICATION_RELEASE : versions
    PUBLICATION_RELEASE ||--|{ PUBLICATION_AUDIT : records
    PUBLICATION_RELEASE ||--o{ PUBLICATION_DEPENDENCY : owner
    PUBLICATION_RELEASE ||--o{ PUBLICATION_DEPENDENCY : target
    PUBLICATION_RELEASE ||--|| FEATURE_SNAPSHOT : contains
```

FEATURE_SNAPSHOT represents one of eight physical tables. The composition root binds each kind to its feature's snapshot adapter. Each row has a foreign key to its release and a validated JSONB document. The release ledger stores indexed state, order and dates. A dependency edge is keyed by owner and target revision UUID. Links are validated by target kind before commit. The owner document retains their meaning and order.

| Owner | Snapshot types | Required relationships |
|---|---|---|
| Legal content | source, rule | Source holds official URL, authority and locator. Rule requires sources and a legal reference. It cannot be approved without an applicable start date. No executable expressions. |
| Learning | chapter, topic, concept, lesson | All cite sources. Topic pins a chapter. Concept pins a topic and optional prerequisite concepts. Lesson pins a topic and one or more concepts. |
| Questions | question | One stable pool, a concept set, sources, translated prompt, choices, answer reference, explanation and difficulty. |
| Citizenship guidance | guide | Sources, translated disclaimer, ordered steps and checklists, Canadian government handoff per step. |
| Administration | identity, release, dependency, audit | Shared editorial workflow. No generic write access for learners. |

The model avoids a country dimension. Order is positive position with key as a deterministic tie breaker. Lists can be filtered by parent or direct dependency. Prerequisites describe learning relationships independently of mastery or probability. The importer checks the latest non-rejected concept graph plus new entries using a topological sort. A cycle blocks the complete batch.

## Visibility and correctness

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> InReview: author submits
    InReview --> Rejected: independent rejection
    InReview --> Approved: independent approval
    Approved --> Rejected: correction or rejection
    Approved --> Published: reviewer publishes
    Published --> Superseded: successor published
    Published --> Withdrawn: reviewer withdraws
    Published --> Expired: cutoff reached
```

Expiry is derived at read time in UTC. The invalid set starts with noncurrent releases, future start dates and reached effective or review cutoffs. PostgreSQL follows reverse dependency edges recursively. A dependent release can retain its recorded publication decision while becoming invisible. A corrected source never silently replaces a pin. Approve its successor and reissue affected dependent revisions in dependency order. History remains available to authorized staff.

One transaction-scoped advisory lock serializes editorial writes. A partial unique index prevents two published releases for one key. A conflicting stale version fails. Audit entries and owner changes share the same unit of work. Database triggers block edits and deletion of snapshots, identities, links and audit entries and changes to the fixed release fields. The decision fields remain mutable through the authorized service. Enforce least privilege on database roles separately.

Content reads do not acquire the editorial lock. They select visible IDs, then load immutable documents in a batch. A withdrawal affects subsequent selection queries. Already delivered responses cannot be recalled. The application sets no-store. Measure graph traversal, Python graph validation and editorial lock contention at production scale before considering materialized dependency paths. JSONB simplifies atomic translation and answer consistency. Application validation remains necessary for nested structure. Introduce indexed projections only for measured queries.

## Contracts and extensions

- `ApprovedReferences.resolve` looks up a current source by exact key, revision and locale. `ApprovedQuestions.select_questions` requires an explicit practice or mock pool. Both are implemented by the transaction-bound catalog. Only practice presentation is routed publicly. Mock inventory, internal keys and scoring have no learner endpoint.
- Concept IDs and prerequisite edges support future Knowledge Space Theory, BLIM, PoLIM and recommendation experiments. Keep response observations, model version, estimated parameters and learner state separate. No mastery or probability is inferred from an edge.
- Future spaced repetition should reference learner and stable concept separately from the exact content revision shown. No history is captured here.
- Future audio assets should bind to a revision, locale and independent rights evidence. A new question format needs its own validation and an explicit public projection with leakage tests.
- Future LLM or RAG features must use licensed, current revisions, exclude private keys and mock inventory, pin citations and suppress derived artifacts on withdrawal. A pgvector projection would be rebuildable and independently gated. No generated explanations, embeddings or model dependencies ship here.
