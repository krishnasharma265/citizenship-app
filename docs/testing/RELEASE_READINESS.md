# Phase 8H release readiness · 2026-12-20

**Hold.** [Backend checks](INTEGRATION_TEST_REPORT.md) passed. [Native acceptance](DEVICE_TEST_REPORT.md) remains blocked. No APK, publication, deployment or Phase 9 work.

## Before requesting Phase 9

1. Restore the pinned Flutter toolchain, rerun dependency resolution, analysis and all tests, build and install Android debug, then verify actual backend journeys on an emulator and physical hardware. Record separate macOS and Xcode evidence for iOS.
2. Complete recovery, accessibility, storage, account isolation and lifecycle checks in the device report. Triage [open issues](KNOWN_ISSUES.md), fix any critical or high defects and rerun affected regressions.
3. Obtain explicit owner approval for the next scope and acceptance criteria. Carry unresolved release gates forward.

## Before public release

Retain [security gates](../SECURITY.md), operational email and worker checks, backup and erasure verification, privacy and legal review, support, capacity, signing and independent accessibility review. Require current official evidence, applicability, rights, independent bilingual editorial approval and examination verification for the Canadian inventory. Preserve separate question pools. Synthetic results confer no publication authority.
