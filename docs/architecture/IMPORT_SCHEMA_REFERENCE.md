# Import schema v1

Download the [JSON schema](../../admin/public/import-v1/schema.json), [JSON example](../../admin/public/import-v1/example.json) and [CSV example](../../admin/public/import-v1/example.csv). Both examples represent the same ten synthetic records. They use the testing-only synthetic8d- namespace, pending reuse and illustrative values. They are unsuitable for publication. Never turn a template into production evidence.

## Envelope and limits

- UTF-8, optional BOM, 1–500 records, up to 2,097,152 raw bytes, up to 10,000 distinct keys including references. No compression or multipart wrapper.
- JSON uses exactly two top-level fields. schema_version is integer 1 and items is an array of complete documents. Repeated properties are invalid.
- CSV uses a comma delimiter and the exact header below. Each logical data row contains version 1, kind, stable key, decimal revision and a quoted JSON object containing the remaining fields. Double internal quotes according to CSV rules. Keep nested translations, option lists, source pins and guide steps in the fields object. Do not repeat header fields there. The Python CSV parser also limits each field to 131,072 characters. Use JSON for larger nested documents.

```csv
schema_version,kind,key,revision,fields
```

## Selections

| Selection | Document | Required relationships and content |
|---|---|---|
| mixed | Any supported kind | Exact references can be in any order within the file |
| source | source | Bilingual title and authority, official HTTPS URL and locator |
| chapter | chapter | Title and sources |
| topic | topic | Title, chapter and sources |
| concept | concept | Title, topic, sources and optional prerequisites and description |
| lesson | lesson | Title, body, topic, concepts and sources |
| practice or mock | question | Matching pool, format, prompt, options, correct choice, explanation, difficulty, concepts and sources |
| guide | guide | Title, disclaimer, sources and ordered steps containing instruction, checklist and handoff |

Document checklists are nested bilingual arrays in guide steps. A guide may use category documents. No separate checklist identity exists. Rule and examination specification documents are excluded from bulk imports. Preview and final domain checks are authoritative over the structural JSON schema.

Use bilingual en and fr objects for every translated field. Use plain text, positive consecutive integer revisions, stable lowercase keys and exact key/revision pins. Supply review_due and preserve inclusive effective starts and exclusive ends. Record verification, rights, source classification and licensing details only when substantiated. See the [authoring guide](../CONTENT_AUTHORING_GUIDE.md) and [source verification policy](SOURCE_VERIFICATION_POLICY.md).

## Collision policy

| Policy | Unseen key | Existing key |
|---|---|---|
| create | Require revision 1 | Error |
| skip | Require revision 1 | Skip same kind and pool without updating or repinning |
| revise | Require revision 1 | Require exactly the latest revision plus one |

Repeated stable keys inside a file are errors under every policy. One batch cannot contain multiple revisions of one key. Duplicate counts include existing keys and records sharing a key within the file. Skipped records still undergo document schema and identity checks. No skipped record supplies a new dependency. The service never infers a revision number, changes question inventory, or merges text.
