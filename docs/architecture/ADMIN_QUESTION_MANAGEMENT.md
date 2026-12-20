# Question and exam administration

## Authoring

The [staff application](../../admin/README.md) uses the existing authenticated editorial API. Editors and reviewers can inspect both inventories. Only editors author new revisions. The author submits for independent review. A reviewer may withdraw published questions with a reason. Withdrawal archives the publication and retains its history. There is no hard delete or pool transfer.

Each save sends one document through the existing import contract. A draft edit or a change to published material appends the next revision of the same key. Concurrent writers must reload on conflict. Decision requests carry the observed release version. The server validates bilingual prompts, options, explanations, a single correct choice, format, difficulty, source pins and concept links. Previews render plain text. Inspect the exact revision before making a decision.

## Reading the counts

The table and statistics share filters. State, difficulty and format totals include historical revisions. Eligible counts use the learner visibility predicate, including dependency validity. Every eligible question has both languages. One bilingual question contributes one selection slot even when both languages are enabled.

Coverage follows exact concept, topic and chapter revisions. Multiple matching links count the question once. Chapter and topic counts measure distinct eligible coverage under the selected filters. A newer draft does not remove an eligible publication. A withdrawn question or hidden dependency can reduce availability immediately. Existing attempt snapshots remain pinned.

## Rule proposals

The [exam engine](EXAMINATION_ENGINE.md) reads reviewed revision 1 from code. The proposal history starts at revision 2 of `canada-mock`. Enter positive whole numbers for duration in seconds, count and threshold. The threshold cannot exceed the count. Select a nonempty set of supported languages and formats and use the existing distinct random mock selection policy. Supply effective dates and a review deadline after the start, with exact source revisions. A source association alone does not certify official evidence.

Before submission, compare the count to the sum of eligible mock questions of the selected formats. The server recalculates this under the editorial write lock. This check reserves no questions. Future availability can change. The runtime retains its own shortage protection. Proposals may enter review, but approval and activation are disabled even through direct API calls. Any future activation requires separate authorization, independent evidence review and renewed eligibility checks.

## Operational boundary

Follow the [migration guidance](../DATABASE_DESIGN.md#phase-9c-examination-proposals). Keep synthetic fixtures in disposable testing environments. Follow the [review workflow](EDITORIAL_WORKFLOW.md). Bulk authoring and production content remain outside scope.
