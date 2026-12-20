# Phase 8H device verification · 2026-12-20

**Blocked on Linux.** The ignored mobile/android/local.properties pointed to a missing /tmp/cp8/flutter SDK. No usable Flutter, Dart, Android SDK, Java, ADB or emulator was found. USB product listings showed controllers, lighting and camera only. ADB authorization and wireless device presence are unknown. No SDK was installed.

From mobile/ the following commands each stopped at command lookup (exit 127).

```sh
flutter doctor -v
dart --version
java -version
adb devices -l
emulator -list-avds
flutter devices
flutter pub get
flutter analyze --no-pub
flutter test --no-pub
flutter build apk --debug --dart-define=APP_ENV=development --dart-define=BACKEND_ORIGIN=http://localhost:8000
```

No APK, install, launch or app-to-server request. Zero emulator and physical-device runs. No macOS, Xcode, iOS simulator or iPhone run. Prior widget results remain historical.

## Resume with installed tooling

Follow [mobile setup](../../mobile/README.md#phase-8h-android-setup). Record model, OS, API level, locale, screen size, build revision and outcome for each target. Use only disposable accounts. Redact tokens, links containing secrets and personal data.

| Pending native check | Evidence required |
|---|---|
| Cold launch and restoration | Check Keystore-backed storage on Android and Keychain on iOS. Restart, revoke elsewhere, reopen and verify private views close. Repeat after logout, deletion and account switch. |
| Display and input | Persist language, theme and bold settings across restart. Check small and large screens, keyboard focus, scrolling, double text size and TalkBack or VoiceOver reading order. |
| Guidance | Confirm before opening an allowlisted HTTPS destination in the external browser. Withdraw the source during confirmation and verify the link stays closed. |
| Recovery | Interrupt connectivity during refresh, practice and timed answers. Background and terminate the app across the deadline. Reopen, reconcile server state, retry and verify a single result and unchanged evidence counts. |

## Phase 8H.1 · Ubuntu recovery · 2026-12-20

The earlier command failures describe the initial environment. Ubuntu 26.04 LTS x86_64 had curl, git, tar, xz, unzip, zip, PostgreSQL 18 and the locked Python environment. No usable Flutter, standalone Dart, JDK, SDK Manager or ADB was initially available. The ignored android/local.properties referenced a missing temporary directory.

### User-local installation

Run the following in Bash on a **fresh** workstation with the prerequisites above. The JDK URL tracks Corretto 17 patch releases. The project targets Java 17. Flutter 3.50.3 stable supplies Dart 3.14.3. Verify the Flutter revision against mobile/.metadata. Keep the committed Android Gradle plugin, Kotlin plugin, wrapper and pubspec.lock unchanged.

```bash
set -eo pipefail
root="$HOME/.local/opt/citizenpath"
mkdir -p "$root"
(
  cd "$root"
  mkdir jdk17 android
  curl -fsSL --retry 3 https://corretto.aws/downloads/latest/amazon-corretto-17-x64-linux-jdk.tar.gz | tar -xz --strip-components=1 -C jdk17
  curl -fsSL --retry 3 https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_3.50.3-stable.tar.xz | tar -xJ
  curl -fsSL --retry 3 https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip -o cli.zip
  unzip -q cli.zip -d android
  mv android/cmdline-tools android/tools-temp
  mkdir android/cmdline-tools
  mv android/tools-temp android/cmdline-tools/latest
)
cat > "$root/env" <<'ENV'
export FLUTTER_ROOT="$HOME/.local/opt/citizenpath/flutter"
export JAVA_HOME="$HOME/.local/opt/citizenpath/jdk17"
export ANDROID_HOME="$HOME/.local/opt/citizenpath/android"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
case ":$PATH:" in
  *":$FLUTTER_ROOT/bin:"*) ;;
  *) export PATH="$FLUTTER_ROOT/bin:$JAVA_HOME/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH" ;;
esac
ENV
for file in "$HOME/.bashrc" "$HOME/.profile"; do
  grep -qF '.local/opt/citizenpath/env' "$file" || printf '\n[ ! -f "$HOME/.local/opt/citizenpath/env" ] || . "$HOME/.local/opt/citizenpath/env"\n' >> "$file"
done
source "$root/env"
java -version
sdkmanager --version
flutter --version
dart --version
sdkmanager 'platform-tools' 'build-tools;37.0.0' 'platforms;android-37.0'
sdkmanager 'cmake;3.22.1' 'platforms;android-35' 'platforms;android-36' 'build-tools;36.0.0' 'ndk;28.2.13676358'
```

Review the SDK terms interactively. Only the standard Android SDK license was authorized for this installation. Start a fresh terminal or source the env file in an existing one. Check the ignored mobile/android/local.properties entries flutter.sdk and sdk.dir against FLUTTER_ROOT and ANDROID_HOME. Preserve any unrelated settings.

### Local service lifecycle

This host uses a dedicated PostgreSQL cluster on 127.0.0.1 port 55434, database cp_device for the physical-device run. The earlier cp_dev database remains separate. The device-env file selects testing mode with local encrypted mail and dedicated keys. The owner-only state directory contains the cluster and generated credentials. Keep it private. No production data, SMTP or published inventory is required. The API and worker run as transient user services. After a reboot or intentional shutdown, restart from the repository root with the existing private environment.

```bash
D="$HOME/.local/state/citizenpath-8h1"
cd backend
/usr/lib/postgresql/18/bin/pg_ctl -D "$D/db" -l "$D/postgres.log" start
( source "$D/device-env" && .venv/bin/alembic upgrade head )
systemd-run --user --unit=cp8h1-api --collect --working-directory="$PWD" /bin/bash -c 'source "$HOME/.local/state/citizenpath-8h1/device-env" && exec .venv/bin/uvicorn citizenpath.bootstrap:create_app --factory --no-access-log --host 127.0.0.1 --port 8000'
systemd-run --user --unit=cp8h1-worker --collect --working-directory="$PWD" /bin/bash -c 'source "$HOME/.local/state/citizenpath-8h1/device-env" && exec .venv/bin/python -m citizenpath.workers.run'
```

### Physical Android handoff

1. Use a dedicated test phone. Enable Developer options and USB debugging. Connect a data cable, unlock the phone and approve the RSA fingerprint only for the trusted workstation.
2. From mobile/ run the following. Use the serial shown as **device**. For unauthorized, unlock and approve. For permission errors check local USB access rules before changing any system settings. Never run adb as root.
3. Confirm that both probes return ok before launching. USB reverse keeps the origin at localhost and avoids opening a LAN listener.

```bash
source "$HOME/.local/opt/citizenpath/env"
systemctl --user is-active cp8h1-api cp8h1-worker
curl -fsS http://localhost:8000/health/{live,ready}
adb devices -l
flutter devices
read -rp 'Authorized phone serial: ' serial
adb -s "$serial" reverse tcp:8000 tcp:8000
adb -s "$serial" reverse --list
adb -s "$serial" install -r build/app/outputs/flutter-apk/app-debug.apk
adb -s "$serial" shell am start -W -n ca.citizenpath.citizenpath/.MainActivity
```

4. In Profile run Check backend connection. Verify an authenticated request separately with a disposable account. Development email stays encrypted locally. For a test registration, use the Python portion of [Accounts and mail](../../README.md#accounts-and-mail) from backend/ with the private env sourced and .venv/bin/python in a private terminal. Never record the token. Use the verified phone learner below for the populated catalogue. Keep test-only approvals isolated.
5. Complete the native checks above. Reapply reverse after reconnecting. Remove the mapping with `adb -s "$serial" reverse --remove tcp:8000` and disable USB debugging when finished. To stop local services while retaining the cluster use the commands below.

```bash
systemctl --user stop cp8h1-api cp8h1-worker
/usr/lib/postgresql/18/bin/pg_ctl -D "$HOME/.local/state/citizenpath-8h1/db" stop
```

### Toolchain checks and debug build

From mobile/ use the following commands. Gradle installed Android CMake 3.22.1 and platform 35 automatically during recovery. The JNI plugins compile against 35. The setup above includes it explicitly. Flutter uses platform 36 and NDK 28.2.13676358. Platform and build-tools 37 were installed first and remain available alongside the pinned project requirements.

```bash
source "$HOME/.local/opt/citizenpath/env"
flutter doctor -v
flutter pub get --enforce-lockfile
flutter gen-l10n
flutter analyze --no-pub
flutter test --no-pub -r expanded
export GRADLE_OPTS="-Dorg.gradle.workers.max=3 -Dorg.gradle.jvmargs=-Xmx4g"
flutter build apk --debug --no-pub --dart-define=APP_ENV=development --dart-define=BACKEND_ORIGIN=http://localhost:8000
apk=build/app/outputs/flutter-apk/app-debug.apk
"$ANDROID_HOME/build-tools/37.0.0/apksigner" verify --verbose "$apk"
"$ANDROID_HOME/build-tools/37.0.0/aapt" dump badging "$apk"
```

Doctor detected Flutter 3.50.3, Corretto 17, SDK 37.0.0, Chrome, Linux and working network resources. It reported some unaccepted Android licenses and missing Linux desktop dependencies (clang++, CMake, Ninja, GTK 3 development files and eglinfo). The standard Android SDK license is accepted. No other agreements were accepted. No system packages were installed. ADB 1.0.41 from platform-tools 37.0.3 listed no phone. No emulator or iOS execution.

**Build passed.** The debug APK at mobile/build/app/outputs/flutter-apk/app-debug.apk is approximately 162 MiB. APK Signature Scheme v2 verified. Package ca.citizenpath.citizenpath version 0.1.0+1 launches through .MainActivity. Use an API 24 or newer test device supporting arm64-v8a, armeabi-v7a or x86_64. Compile and target API are 36. The final ADB check found no Android target. Install, launch and runtime connectivity remain pending.


### Physical-device inventory · 2026-12-20

The loopback API and worker use cp_device. Both probes returned HTTP 200. API registration, worker email verification, learner login, profile, progress, empty attempt history and logout passed. Separate MFA editor and reviewer sessions imported, submitted and approved 128 synthetic revisions including two source references. Automated fixture approval confers no legal or editorial release authority. Normal catalogue visibility was zero. The test records expire at **2027-01-03 00:00 UTC**.

Use a private local terminal to read the disposable login with `cat ~/.local/state/citizenpath-8h1/learner.json`. Keep the password out of screenshots and reports.

- [ ] Follow the USB install steps above and check Profile connectivity.
- [ ] Sign in, restart and verify session restoration.
- [ ] Switch EN/FR and theme. Check five chapters, ten topics and ten lessons. Complete a lesson.
- [ ] Start practice from the 50-item pool. Submit answers and check feedback and progress.
- [ ] Start a 20-question mock from the separate 40-item pool. Background, resume, submit and check history.
- [ ] Open the synthetic citizenship checklist and confirm the official link prompt.
- [ ] Sign out and verify private data disappears. Remove the USB mapping.

The existing APK checksum matched the earlier build. ADB listed no phone. All checklist items await physical verification.
