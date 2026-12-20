# Editorial review

Open **Review** at `/review`. Pending review is the initial filter. Use the Approved and Published queues or select any state. Search by stable key, title, prompt or legal statement. Language narrows translated search and filters the declared languages of exam proposals. Standard documents always require both languages. The shared queue orders by review deadline and uses 20 rows per page. The current authorization model has no reviewer assignments.

## Permission matrix

| Operation | Editor | Reviewer | Auditor | Learner |
|---|---|---|---|---|
| Inspect queue, exact revision, comments and evidence | Yes | Yes | No | No |
| Author next revision | Yes | No | No | No |
| Submit draft | Own only | No | No | No |
| Comment on pending review | No | Yes | No | No |
| Correct, reject, approve or publish | No | Independent only | No | No |
| Withdraw published content | No | Yes | No | No |
| Read global audit API | No | No | Yes | No |
| Activate proposed exam rules | No | No | No | No |

Approval and publication both require content:approve. A reviewer may publish their own independent approval. The author cannot approve or publish even following a role change. No administrator override exists. See [staff authentication](ADMIN_AUTHORIZATION.md).

## Exact revision transitions

| From | Action | Result |
|---|---|---|
| draft | submit | in_review |
| in_review | comment | in_review with a new version |
| in_review | approve | approved, still hidden |
| in_review or approved | correct or reject | rejected |
| approved | publish | published |
| published | publish a successor | superseded |
| published | withdraw | withdrawn |

A correction records an explanation and closes the immutable submission. Create the next complete revision, submit and repeat review. Approval never transfers. A newer draft blocks publication of the older approval and leaves existing live content unchanged. Close obsolete submissions with a rejection or correction. Expiry is derived in UTC.

## Review procedure

1. Open the precise key and revision. Compare both languages, earlier values, answer choices, explanations, references and guidance steps as applicable. Review history is specific to this revision.
2. Expand source pins and independently check the official locator, authority, applicability, rights record and dates. For a dependency inspect its exact key and revision. Automated checks cannot establish legal accuracy or equivalent translations.
3. Add a plain-text note or request corrections. Keep sensitive information and answer keys out of notes. Confirm bilingual and evidence checks only after completing them. Exam proposals can receive feedback but cannot be approved or activated.
4. For authorized material, revisit the Approved queue, verify readiness and the impact on dependent pins, then confirm publication. On conflicts reload and review again. Never automatically retry a decision.
5. Inspect the timeline and verify authorized visibility in both languages. Follow the [publication policy](PUBLICATION_POLICY.md) when evidence changes or urgent withdrawal is needed.
