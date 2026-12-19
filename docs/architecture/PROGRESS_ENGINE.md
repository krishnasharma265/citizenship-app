# Phase 7 progress engine

The service provides descriptive study feedback for Canada. It does not estimate eligibility, validated mastery or the probability of passing a government test. See [evidence semantics](LEARNING_EVIDENCE_CONTRACT.md) and [HTTP routes](../API_DOCUMENTATION.md#phase-7-progress).

```mermaid
flowchart LR
    Q[Practice] --> R[Progress recorder]
    M[Mock finalization] --> R
    L[Learning completion] --> R
    R --> E[(Immutable observations)]
    M --> O[(Completed attempts)]
    E --> A[Authenticated application boundary]
    O -->|Outcome fields only| A
    C[Publication catalog] -->|Curriculum metadata| A
    A --> P[Pure progress calculations]
    A -->|Missed practice revisions| B[Questions public projection]
    B -->|Current practice prompts| A
```

## Scope and aggregation

Reports cover the authenticated learner and an inclusive range of local calendar dates. Default is 90 dates ending today in the supplied IANA zone, UTC by default. Maximum span is 366 dates. The system converts local midnight on the first day and midnight after the last day separately to UTC and uses a half-open interval. This handles 23-hour and 25-hour days. Timezone selection is request-local. A changed zone can move observations across buckets. Load system timezone data on every API host.

Queries restrict learner and instant before loading observations. Sort by timestamp and UUID to break ties deterministically. Batch curriculum reads load active keys, lesson membership and original concept-to-topic-to-chapter paths. Historical mappings follow exact revision pins. The application passes outcome fields from examinations separately. Progress never queries answer keys. A dashboard read is a fresh calculation. There is no aggregate table, scheduled rebuild, reconciliation job or cross-request snapshot. Page boundaries can move as new data arrives.

## Measures

- **Practice and mock accuracy** each equal 100 × correct observations / observations of that kind. Counts include repeated genuine attempts but exclude duplicate submissions. Unanswered finalized mock items count as incorrect. Missing history returns count zero and null percentages. Lesson events and examination pass flags never enter answer denominators.
- **Examinations** count only finalized COMPLETED attempts. Pass rate is 100 × passes / completed attempts. Average percentage is the unweighted mean of their recorded percentages. The history exposes pinned specification revision and outcome only.
- **Areas** use stable keys. An event contributes once to each distinct linked concept, topic and chapter, even when two concepts share a topic. Areas overlap, so summing area counts can overstate overall volume. Current areas without answers appear with zero samples. Retained historical keys are marked current=false when absent from the active tree. Unmapped evidence remains in overall counts.
- **Lessons** count distinct currently visible lesson revisions first completed in the selected range divided by currently visible revisions, multiplied by 100. Group membership uses the lesson's direct topic, its chapter and its linked concepts. Historical lesson_events still includes first completions of superseded, expired and withdrawn revisions. These do not satisfy replacement revisions. A zero denominator yields null.
- **Activity** counts question observations plus lesson completions per local date. A mock contributes its question events on the finalization date. Daily and Monday-start weekly views return active buckets newest first, with independent practice and mock accuracy. First and last weeks may be partial. No events are imputed on gaps.
- **Streaks** count consecutive distinct active local dates within the range. Current is the last run if it ends on the selected end date or the day before, otherwise zero. Longest is the maximum run within the range. Active days counts distinct dates.

## Observed performance

Defaults use 6 observations, low threshold 60%, strong threshold 80% and improvement 15 percentage points. Configure via CITIZENPATH_PROGRESS_MIN_SAMPLE, CITIZENPATH_PROGRESS_LOW, CITIZENPATH_PROGRESS_STRONG and CITIZENPATH_PROGRESS_GAIN. Minimum is at least two and low must be below strong. Percentages are rounded to two decimals for display. Decisions use unrounded ratios.

For each source separately, split ordered observations into equal first and last halves. An odd middle observation counts toward overall accuracy only. Change is last-half accuracy minus first-half accuracy in points. In precedence order, below minimum gives insufficient_evidence and null change, both halves at or above strong gives consistently_strong, gain at or above the improvement threshold gives improving, overall accuracy below low gives low_observed_accuracy, and all other cases give mixed. Weak areas lists every concept/source pair, with low accuracy first. These are observations about this sample. Difficulty, question repetition and selection bias can change the label.

## Educational readiness

Require at least 20 practice answers, three completed mocks in the window and a nonempty published topic inventory. Missing prerequisites return insufficient_evidence and the missing reasons. Otherwise require all three study targets.

1. Practice accuracy reaches the configured strong threshold.
2. At least two of the latest three completed mocks passed under their respective pinned specifications.
3. At least 60% of current stable topic keys have a practice answer linked through its original concept path. Each topic counts once. Lesson reading and mock answers alone do not count as practice coverage.

The status is meets_study_targets or needs_practice with reasons and inputs. These are product defaults, independent of official test rules. Content replacement and window changes can change coverage. This heuristic has no statistical calibration and makes no guarantee.

## Operational limits

Work scales with learner events in the window and published curriculum size. Most lists are paged after grouping. Missed prompts are paged after resolving distinct approved identities in SQL. Measure memory, large curriculum scans, account lock duration and response latency before rollout. If precomputation becomes justified, retain original evidence and compare rebuilt outputs against these formulas.
