# Authoring Canadian study material

Use original bilingual writing. [Discover Canada](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/publications-manuals/discover-canada.html) is the curriculum reference. The [legal baseline](research/legal/CANADA.md) is research material. Never copy an examination bank, assume government text is free to republish, invent a legal citation or infer that study performance demonstrates eligibility.

## Prepare the environment

Follow the [README](../README.md) for keys, PostgreSQL and migrations. The CLI is installed with the backend. An existing verified editor with MFA is required for database-backed operations. Obtain a current access JWT through the [identity flow](API_DOCUMENTATION.md). The CLI prompts privately, fetches its own CSRF context and submits to the API. Never put a token in a file, URL, command argument or shell history. There is no staff promotion or enrollment shortcut.

From `backend/`

```sh
uv sync --locked
uv run python -m citizenpath.import_content --schema
uv run python -m citizenpath.import_content content/canada.demo.json
uv run python -m citizenpath.import_content content/canada.demo.json --dry-run
uv run python -m citizenpath.import_content content/canada.demo.json --apply
```

The default target is http://localhost:8000. For another deployment use `--origin` with the exact configured, trusted HTTPS origin. Never use an untrusted endpoint. The command without a mode validates local structure only. It cannot check database references. Single-document dry runs roll back. Multi-record JSON uses the [bulk preview](architecture/BULK_IMPORT_ARCHITECTURE.md) with mixed selection and explicit revision policy. Preview writes only an import receipt. Apply asks for IMPORT before committing the complete batch. Keep the response IDs for review. No import can publish.

## File contract

Start with the [development bundle](../backend/content/canada.demo.json) and [JSON Schema](../backend/content/bundle.schema.json). Additional cross-field and graph rules are enforced in Python and PostgreSQL. The top level contains `schema_version` equal to 1 and `items` with 1–500 documents. Do not repeat external keys within one file. Split successive revisions across files. The CLI rejects duplicate JSON property names.

| Field | Authoring rule |
|---|---|
| kind, key, revision | Use a globally unique lowercase slug starting with a letter, maximum 80 characters. Use consecutive positive integers beginning with 1. Never change the kind or pool of an existing key. |
| position | Positive number for list order. Arrays preserve option and step order. |
| Translations | Every translated field is an object with nonblank en and fr plain text. No HTML. Review both languages independently for meaning. |
| sources | Every nonsource has at least one exact reference such as `{"key":"regions","revision":1}`. The target must exist in the database or batch. Pin all other relationships in the same form. |
| verified_on, review_due | Use ISO calendar dates. Set a review deadline even for drafts. Leave verification unset until a human checks the full relevant evidence. Use the earliest applicable review or permission cutoff. |
| effective_from, effective_until | Inclusive start and exclusive end. Do not guess commencement. A rule needs a known start for approval. Keep proposals and outdated material unpublished. |
| reuse, rights_record | Leave pending until cleared. Use original for original work, licensed for documented permission or link_only for a source link. Record an evidence locator and any restrictions. A link grants no permission to copy its target. |

Official links are restricted to approved Canadian government HTTPS hosts. Include authority, precise source locator and relevant legal references. Check redirects manually. The API never fetches a submitted URL.

## Curriculum and item review

Use a Discover Canada chapter or region, then topic, concept and lesson. Add prerequisites only when educationally justified. Prefer concept identifiers that survive wording changes. Choose a matching topic and verify the intended prerequisite sequence in both languages.

Multiple-choice questions require 2–8 options with unique keys and distinct translated labels. Set `correct` to one existing key. True/false requires exactly `true` with True/Vrai and `false` with False/Faux. Include a translated explanation, at least one concept, difficulty introductory/intermediate/advanced and exactly one pool. Avoid answer hints in titles, option order or prompt wording. Do not duplicate mock content under practice keys.

For a roadmap include an educational disclaimer, ordered actions, general document checks and official handoff URLs. No personal conclusions, document intake or application submission. Legal rules are editorial statements only.

## Submit and approve

1. Import under the author account. Inspect the UUID through GET /api/v1/admin/content/{identity}. Keep the returned version.
2. POST to /api/v1/admin/content/{identity}/actions with `{"action":"submit","version":1,"reason":"ready_for_review"}`. Use the authenticated CSRF procedure for every mutation.
3. A different reviewer checks evidence, dates, rights, bilingual equivalence, answer accuracy, disclosures and dependency pins. Approve and publish sources before dependent items. Send approve with bilingual=true after independent verification, then publish with the returned version. See the [workflow](architecture/EDITORIAL_WORKFLOW.md). Do not put private notes in reason codes.
4. Check both public locales and the audit trail. For a correction, import the next complete revision. For urgent removal, a reviewer sends withdraw with a nonblank comment and the current version. Check that affected descendants disappear. Expired or withdrawn records cannot be republished in place.

An identical normalized import returns unchanged. A changed payload under an existing revision or a skipped revision returns 409. Wrong references, self-links, cycles and invalid translations are rejected. A stale action returns 412. Reload metadata before retrying. Rejection freezes the submitted record. Start another revision to correct it.

## Development bundle

Ten draft candidates include two sources, one chapter, one topic, two concepts, one lesson, one practice question, one mock question and one two-step roadmap. The two original examples cover Canadian geography. They are unofficial, unverified and not for release. The source leads are [Canada’s Regions](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/publications-manuals/discover-canada/read-online/canadas-regions.html) and [IRCC application instructions](https://www.canada.ca/en/immigration-refugees-citizenship/services/canadian-citizenship/adult-minor/how.html). No sample legal rules or official test questions are included. Review dates are illustrative editorial deadlines. No sample has verification or licensing approval.

## Legal snapshots

Source, rule and guide revisions also follow the [source verification policy](architecture/SOURCE_VERIFICATION_POLICY.md). Complete the evidence fields and source classification or guide category as applicable before requesting approval. Reissue legacy records that lack evidence. The [staff workflow](architecture/LEGAL_CONTENT_MANAGEMENT.md) covers preview, verification and impact checks.
