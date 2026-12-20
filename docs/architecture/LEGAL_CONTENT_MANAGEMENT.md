# Canadian legal content management

The staff workspace at `/legal` uses the existing publication identity, release, exact dependency, immutable snapshot and audit models. The legal content module owns source and rule documents. Citizenship guidance owns guides. Administration resolves references and applies the [editorial workflow](EDITORIAL_WORKFLOW.md). No legal claim from research is imported or certified automatically.

## Records

| Workspace | Document | Fields |
|---|---|---|
| Official sources | source | English and French title and authority, official URL, locator, classification and legal reference |
| Citizenship requirements | rule | Bilingual statement, legislative reference, exact source revisions and effective period |
| Guidance and roadmaps | guide | Category, bilingual title and disclaimer, ordered instructions, document checklist entries, official handoffs and source pins |

Guide categories cover requirements, applications, documents and examination guidance. Each step has an official handoff and at least one bilingual checklist item. Rules remain educational text. No personal facts are collected and no eligibility decision is made. Learner response fields and exam policy remain unchanged.

## Authoring and inspection

1. An editor creates a stable key or opens the latest revision to create its successor. Editing a draft also appends a revision. Preserve ordering and check every existing source pin. The editor clears the verification date, review deadline, reuse decision and evidence when revising.
2. Complete both languages. Enter only substantiated evidence under the [verification policy](SOURCE_VERIFICATION_POLICY.md). Preview as plain text. Validate draft uses a rollback-only server import. Saving creates a frozen snapshot. A structurally valid draft can lack publication evidence.
3. The author submits the exact revision. A reviewer checks it independently, adds comments, requests corrections or approves. Publication is a separate action. Reviewers may withdraw a publication with an explanation. Withdrawal archives it without destroying previous references.
4. Use Revision history to filter by stable key. Open each revision for earlier values, licensing fields, evidence, reviewer and decision timeline. Associated content on a source follows reverse dependencies recursively from the exact source UUID. The affected filter selects published records hidden from learners. Check each pinned dependency because several may be unavailable.
5. Reissue dependent revisions explicitly after changing a source. A replacement never retargets historical pins. Withdrawal and expiry retain the existing learner, practice and examination validity rules.

## Access and data handling

Editors and reviewers can read records, dependency summaries and the revision timeline. Only editors can author. Reviewers cannot approve or publish their own work. Auditors retain their separate global audit API. All staff writes use the existing authenticated Origin and CSRF checks, expected revision or version, transaction and audit path. Source URLs and handoffs are displayed as text. The service never opens, crawls or downloads them.
