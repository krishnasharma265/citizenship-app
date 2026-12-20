# Phase 8H issues · 2026-12-20

No critical or high product defect was reproduced in the executed checks. Mobile severity remains unassessed where execution was blocked.

| Severity | Finding and impact | Disposition |
|---|---|---|
| High verification blocker | Missing Flutter and Android tooling, stale local SDK path and no verified target prevent compilation and native acceptance. iOS requires a Mac. | Open. Follow [setup](../../mobile/README.md#phase-8h-android-setup) and [device checks](DEVICE_TEST_REPORT.md). |
| Medium test gap | Separate checks lacked a combined bilingual study, guide and duplicate activity regression through editorial approval. | Resolved with test_study_history. Two repeated writes per event produced one count each. |
| Low maintenance | Starlette warns that TestClient usage with httpx is deprecated. Future upgrades may break tests. | Open. Evaluate httpx2 during a planned dependency review. No dependency changes here. |

The initial socket denial and restart port collision were local execution issues. Approved loopback access and explicit port 55433 resolved them. No runtime security or transaction controls changed.
