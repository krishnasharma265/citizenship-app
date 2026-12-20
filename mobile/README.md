# CitizenPath mobile

Independent bilingual Canadian study companion for Android and iOS. Phase 8C adds a protected home dashboard and a public study library to [learner authentication](../docs/MOBILE_AUTHENTICATION.md). Phase 8D enables guest and signed-in practice in Test. Phase 8E adds timed mock examinations for signed-in learners. Phase 8F adds private learning analytics in Progress. Phase 8G adds Profile, persistent display preferences, account security, draft information and public citizenship guidance.

[English dashboard](../docs/screenshots/dashboard-en.png) · [French dark dashboard](../docs/screenshots/dashboard-fr-dark.png) · [French test reader](../docs/screenshots/reader-fr-test.png) · [Architecture](../docs/architecture/MOBILE_ARCHITECTURE.md) · [Design system](../docs/architecture/DESIGN_SYSTEM.md)

## Learning flow

Choose guest browsing on Welcome or sign in and open Study. Switch EN/FR in the header to request localized chapters, topics, lessons and source references. Search filters the current list by title. Signed-in readers can filter chapters and topics with remaining lessons. Previous and next follow the full topic order.

The [HTTP contract](../docs/API_DOCUMENTATION.md) supplies the following data under `/api/v1`.

| Screen | Requests |
|---|---|
| Home | GET /me/progress plus /chapters, /activity, /streaks and /weak-areas under that path. Public chapter and, when needed, concept titles |
| Library | GET /learning/chapter, /learning/topic?parent=key and /lessons?related=key. GET /me/progress/topics for signed-in topic indicators |
| Reader | GET /lessons/{key} followed by GET /references/{key}?revision=N for each distinct pin |
| Complete | PUT /me/completions/{revision_id} with bearer, signed CSRF header, matching cookie and exact Origin. No request body |

The dashboard uses the server default 90-day UTC window. Recent activity lists up to three active dates. The review summary resolves up to three current concepts from the first ten server-ranked rows classified as low observed accuracy. No scores or recommendations are calculated locally. The greeting reflects activity because the profile has no display name.

The catalogue follows backend pagination. Riverpod shares requests by level, parent and language. Public list entries can be reused for three minutes after creation. Opening a reader checks the exact revision and its references. Resuming the app rechecks the open reader. A failed reference blocks the body. There is no offline lesson store. Use Refresh to reload lists or reports and Retry after network errors.

The last opened unfinished lesson and confirmed lesson checkmarks exist only in the current authenticated session. The API exposes aggregate counts without an individual completion list or last-read cursor. Without a matching bookmark, Continue learning opens the library when lessons exist. Repeating the exact completion is safe. Only a successful 204 updates indicators and invalidates progress. No guest writes are queued.

The development inventory contains drafts. An empty catalogue is expected. Keep rights, source, currency, reviewer, accessibility, bilingual and release gates in force. The previews use empty dashboard fixtures and an explicitly synthetic reader from test code. They are headless Flutter renders.

## Practice

On Welcome choose guest practice, or sign in and select Practice questions on Home or open Test. Choose all chapters, one chapter or one topic, a difficulty and 1–50 questions. The session language is the UI language at creation. Switching the interface language during a session preserves the server’s question and explanation language.

| Phase 5 endpoint under `/api/v1` | Client behaviour |
|---|---|
| POST /practice/sessions | Sends locale, length and selected chapter, topic and difficulty. Creation is never automatically repeated. If the response is lost, check signed-in history before starting again. |
| GET /practice/sessions/{sid} | Fetches the current turn after feedback or continuation. Revalidates an open, unsubmitted question on foreground or tab return. |
| POST /practice/answers | Sends session, revision and opaque choice IDs with one UUID per submission. The server returns correctness, correct answer, explanation, references and completion. |
| GET /me/practice | Signed-in history in pages of 20, including past results and continuation of unfinished sessions. |

Both POSTs acquire signed CSRF context and use exact Origin. Signed-in calls use the shared bearer lifecycle. A rejected bearer can trigger one rotation and an identical keyed grading retry. Timeouts and other uncertain outcomes lock the choice until explicit retry with the same key and body. Leaving discards pending local retry state. History can resume from the server’s next turn but cannot reconstruct lost explanations. Guest credentials stay in memory, travel only in X-Practice-Token for continuation and grading, and expire server-side after two hours. Guests have no account history or progress writes.

The question view renders only the server prompt, format and ordered options. View the explanation after submission, then advance to the next turn or summary. Summaries count server-returned results. The app invalidates authenticated dashboard and progress data after grading. If a question is withdrawn or a session is unavailable, start a new session. For insufficient inventory, reduce the count or broaden the filters.

### Isolated development inventory

The [test fixture](../backend/tests/test_mobile_inventory.py) generates one synthetic chapter, two topics, two concepts and six original bilingual card exercises. Four questions use multiple choice and two use true/false. Each topic has one question per difficulty. It links to the existing Canadian regions bibliographic entry. Test metadata is limited to the test environment and expires at the next UTC date boundary. No official exam content or claim of production verification is included.

From backend/ use the [isolated PostgreSQL setup](../README.md) with a disposable, empty cp_test database on 127.0.0.1 port 55433 and POSTGRES_TEST_PASSWORD set. Run `.venv/bin/pytest tests/test_mobile_inventory.py -q`. The fixture imports drafts, submits them as the test editor, approves them as a separate test reviewer, and exercises the six questions in both languages. It also verifies exclusion under non-testing settings. Use a fresh database for each isolated run and discard it afterwards. Never export fixture rows into a real catalogue. The application and production image contain no fixture bundle. No credentials, answers or test inventory are included in mobile assets.

## Timed mock exams

Sign in, then open Mock exam from Home or Test. The authenticated overview lists active attempts first and supplies the current instructions. Select English or French before creation. The question language is fixed for that attempt. Exam rules come from the [backend](../docs/architecture/EXAMINATION_ENGINE.md). The drill is an independent learning exercise with no official effect.

| [API](../docs/API_DOCUMENTATION.md#phase-6-mock-examinations) | Mobile behaviour |
|---|---|
| GET /attempts | Page through active, completed and invalidated attempts. An existing active attempt takes priority over starting another. |
| POST /attempts | Bind one UUID to a creation request and its locale. Retry uncertain creation with the same key. |
| GET /attempts/{aid} | Resume with server-saved choices, current version, time and authorized content. Reload after interruption or concurrent changes. |
| PUT /attempts/{aid}/answers/{position} | Save the exact question revision and opaque option with the quoted current version. Serialize changes. Do not resend a stale choice with a new version. |
| POST /attempts/{aid}/submit | Require confirmation and send If-Match for manual submission. At zero request timeout_only=true. The server clock and finalizer control settlement. |

The countdown uses the difference between deadline and server_time and a monotonic elapsed clock. The final tenth of the attempt triggers a visual and semantic warning. The app checks the server on return. There is no pause or extra time offline. Network delay may affect the display. PostgreSQL decides whether each save arrived in time.

A save is confirmed only by a successful version update or a reconciled server response. When a write is uncertain, further edits and manual submission wait for reconciliation. A lost submission response can be recovered by reading the attempt. The timeout path locks editing, requests settlement and retries while the running app can execute. When the OS suspends or kills the process, the backend deadline worker remains responsible for due attempts. Reopen the exam history and select the attempt to recover it. No answers or answer keys are persisted by Flutter. Local flags, question position and unconfirmed selections do not survive process death.

The result and pass flag come from the server. Invalid attempts have no score. Review is shown only when included in the authorized terminal response. Completed scores can remain available after a withdrawal removes review. No mock request falls back to practice.

### Isolated mock verification

With a fresh disposable test database as described above, run `.venv/bin/pytest tests/test_mobile_exam.py -q` under backend/. The [mock fixture](../backend/tests/test_mobile_exam.py) generates distinct, test-only mock identities according to the current specification. Separate editor and reviewer accounts submit and approve them via the normal workflow. The test withdraws the items and checks review suppression. Use a disposable database separate from any real catalogue. Test approvals do not authorize public delivery.

## Local setup

Use Flutter 3.50.3 with Dart 3.14.3, the versions used for this project. Run from mobile/. Keep pubspec.lock in version control.

```sh
flutter doctor -v
flutter pub get
flutter gen-l10n
flutter devices
```

For Android install the Android SDK, platform tools and a compatible JDK, then start an emulator or attach an authorized device. For iOS use macOS, Xcode and a simulator or provisioned device. Confirm the final app identifiers and signing teams before distribution. The scaffold uses provisional ca.citizenpath.citizenpath identifiers. Android release signing is intentionally unconfigured.

With one Android target connected and the [backend](../README.md) on host port 8000, reverse the device port to preserve the backend's default loopback Host allowlist.

```sh
adb reverse tcp:8000 tcp:8000
flutter run --dart-define=APP_ENV=development --dart-define=BACKEND_ORIGIN=http://localhost:8000
```

For the iOS simulator use the same Flutter command on the Mac without adb. Use an approved HTTPS origin for a physical iPhone. Startup contacts the server only when restoring a saved session. In development, open Profile and select Check backend connection to request /health/live. A successful response confirms application liveness only.

## Build configuration

| Dart define | Values |
|---|---|
| APP_ENV | development by default, testing or production |
| BACKEND_ORIGIN | Bare HTTP or HTTPS origin. Development and testing default to http://localhost:8000. Production requires explicit HTTPS. Supply no credentials, query, fragment or API path. |
| HTTP_TIMEOUT_SECONDS | Integer 1–60, default 12 for connect, send and receive |

Release builds require production settings. Supply the real HTTPS origin through your build system. Dart defines are visible in a compiled app. Never put secrets in them. Local cleartext is restricted in Dart to localhost, 127.0.0.1, ::1 and Android's 10.0.2.2. Android debug XML allows the IPv4 aliases and localhost. Native transport policies still apply.

## Quality checks

```sh
flutter analyze --no-pub
flutter test --no-pub -r expanded
dart format --output=none --set-exit-if-changed lib test tool
```

Edit both ARB files, regenerate and check the generated output before committing. To reproduce the optional headless renders set FLUTTER_ROOT to the SDK directory, then run the following commands. The branding utility rewrites the platform launcher PNGs.

```sh
PREVIEW_FONTS="$FLUTTER_ROOT/bin/cache/artifacts/material_fonts" flutter test tool/previews.dart
flutter test tool/branding.dart
```

Native device testing remains required. See the [test report](../docs/TEST_REPORT.md).

## Phase 8F learning analytics

Sign in and open Progress. Overview shows first completions of current lessons in the selected period, readiness inputs and reasons, practice and mock accuracy, completed examination outcomes and streaks. Study targets are descriptive. Selection, repetition and sample size limit interpretation. No score establishes mastery or predicts an official result.

Study period selects inclusive UTC dates up to 366 days. The default is the server’s last 90 days. Use Refresh to reload the visible section. The authenticated Dio client reads these endpoints under `/api/v1`.

| Section | GET requests |
|---|---|
| Overview | `/me/progress` including examination totals, then `/me/progress/streaks` and `/me/progress/readiness` pinned to the returned dates |
| Chapters, topics, concepts and areas to review | `/me/progress/{chapters,topics,concepts,weak-areas}` and localized `/learning/{chapter,topic,concept}` titles |
| Weekly trends and daily activity | `/me/progress/trends` and `/me/progress/activity` with active periods in reverse chronological order |
| Missed questions | `/me/missed` with locale and one current practice prompt per page |

Bars share a 0–100% scale and include visible text, answer counts and semantic labels. Missing accuracy has no bar. The review list preserves server order and labels each source separately. Use Practise this area on a current row to open practice setup with a chapter, topic or concept filter. An existing open run takes precedence. The backend controls availability and selection. Missed questions allow unsaved recall only. Starting practice does not guarantee the same question.

Private reports live in memory and are discarded when leaving the view or changing sessions. Accepted answers, lesson completion and finalized exams invalidate progress. The visible report reloads on resume. Each request reflects the available evidence at read time. Concurrent activity can shift page boundaries. No new dependencies or native configuration are required.

## Phase 8G profile, settings and guidance

Open Profile after signing in to view account ID, status, account language, optional province or territory and the existing 90-day learning summary. Save account preferences to update the backend. A stale version requires a reload. The API supplies no name, email, photo, device name or location. The separate app language, theme (system, light or dark) and bold text preference apply across accounts on the device and survive sign-out. System text scaling and bold text remain effective.

Account security lists session start times in local time and short ID suffixes. Confirm each revocation or end the listed sessions sequentially with the current one last. If interrupted, refresh and check the remaining list. New sessions created after loading the list are outside that action. Password recovery sends a generic email request. To finish, sign out and follow Sign in → Forgot password → Reset password. There is no in-session password change endpoint.

Account deletion requires the current password, an OTP when applicable, explicit acknowledgement and final confirmation. Acceptance ends access and queues erasure. A failed or ambiguous submission never displays a success message. Help explains access recovery and connection troubleshooting. No support mailbox is configured. Welcome and Profile both link to draft privacy and terms information, educational limitations, independent status and deletion information.

Find the Canadian citizenship journey on Welcome, in Study or in Profile. The ordered roadmap uses published guidance and pinned references. An empty list is expected without approved material. Check marks exist only in the current reader. Opening an official URL requires confirmation and revalidation. The app neither evaluates eligibility nor collects documents.

The existing Flutter platform channel mechanism connects the app to Android SharedPreferences and iOS UserDefaults and opens allowlisted HTTPS links externally. No package changes. Refresh credentials stay in the existing secure store. Verify both bridges, storage isolation, accessibility and browser behaviour on target devices before release.

## Phase 8H Android setup

On a prepared workstation unpack Flutter 3.50.3 from the [SDK archive](https://docs.flutter.dev/install/archive) into a stable user directory. Add its bin directory to the shell PATH and verify bundled Dart 3.14.3. Install Android Studio with its JDK and use SDK Manager to install command-line tools, platform-tools, the project SDK platform, build tools and emulator with a system image. Set JAVA_HOME to the compatible JDK and ANDROID_HOME to the SDK for this shell. Add their bin, platform-tools and emulator directories to PATH. Replace stale SDK paths in ignored android/local.properties. Review licenses with flutter doctor --android-licenses and run flutter doctor -v.

Start an AVD in Device Manager or authorize USB debugging on one test device. From mobile/ run the [device report commands](../docs/testing/DEVICE_TEST_REPORT.md) with flutter gen-l10n after pub get. With the isolated server on localhost and one authorized Android target, run the following.

```sh
adb reverse tcp:8000 tcp:8000
adb install -r build/app/outputs/flutter-apk/app-debug.apk
adb shell am start -n ca.citizenpath.citizenpath/.MainActivity
```

Check Profile connectivity and authenticated calls separately. The origin must match the backend public origin. Keep secrets out of build defines. The APK path above is expected only after a successful build. Test-only synthetic records require the isolated testing backend, never a relaxed publication filter.
