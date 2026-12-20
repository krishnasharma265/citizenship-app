# Administrative analytics

Administrators select 7, 30 or 90 UTC dates. The interval starts at midnight on the first date and excludes the observation instant today. Today is partial. Inventory and backlog reflect current state. Live read queries can observe concurrent commits between aggregates.

| Measure | Definition |
|---|---|
| Accounts | Current retained records including staff and pending accounts. Verified counts credentials with verification time. Legacy unknown registration dates are counted separately and omitted from new registrations and daily growth. |
| Activity | Distinct current learners with progress observations today, over 30 dates or in the selected window. Learning events count observations. Lesson completions count lesson observations, including repeats. |
| D7 retention | Of current learners registered during the selected number of complete dates ending eight days ago, percentage with an observation on exactly registration date plus seven UTC days. Each learner counts once. |
| Practice and mock completion | Completed by observation time divided by starts in the window for each pool, including unfinished or invalidated starts in the denominator. Only current learner accounts contribute. |
| Mock pass rate | Finalized completed attempts with a passing stored result divided by finalized completed attempts among those starts. No regrading. |
| Inventory | Count visible chapter, topic, lesson and question releases using the publication predicate. Practice and independent mock pools stay separate. Each eligible record covers English and French so their sum gives bilingual coverage. |
| Backlog | Revision counts by review state. Source checks include approved or published evidence due within 30 days or incomplete. Licensing checks cover draft through published records with pending or absent rights or missing required terms. |
| Imports | Receipt counts by outcome within the window. Validation and confirmation count separately. |

Rates are percentages. Zero observations give zero activity. A zero denominator gives unavailable. Learner measures with one to four distinct participants are suppressed, including in exports. This limits disclosure without eliminating differencing risk. Account, content and operational totals remain restricted to administrators. Erasure can change historical aggregates.

A successful response establishes backend reachability. The readiness check supplies database status. A failed dashboard request displays an error. Workers have no heartbeat, so their status is unavailable. See [measurements](../testing/ANALYTICS_PERFORMANCE_REPORT.md).
