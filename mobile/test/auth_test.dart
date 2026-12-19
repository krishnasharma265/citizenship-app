import 'dart:async';

import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/app/router.dart';
import 'package:citizenpath/core/network/client.dart';
import 'package:citizenpath/features/auth/session.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'auth_fixture.dart';

void main() {
  late IdentityServer server;
  late MemoryStore store;
  late Session session;
  setUp(() {
    server = IdentityServer();
    store = MemoryStore('a' * 64);
    session = Session(server.client(), store);
  });
  test('restore rotates the secure cookie and isolates credentials', () async {
    await session.restore();
    expect(session.state, SessionState.active);
    expect(store.secret, '1' * 64);
    final request = server.calls.last;
    expect(
      request.headers['Cookie'],
      '__Host-cp_csrf=${'c' * 48}; __Host-cp_refresh=${'a' * 64}',
    );
    expect(request.headers['Origin'], 'https://app.example.org');
    expect(request.headers['X-CSRF-Token'], 'c' * 48);
    expect(request.followRedirects, isFalse);
    await session.get('me');
    expect(server.calls.last.headers.containsKey('Cookie'), isFalse);
    await session.logout();
    expect(server.calls.last.method, 'DELETE');
    expect(server.calls.last.headers['Authorization'], 'Bearer access1');
    expect(store.secret, isNull);
  });
  test('parallel 401 responses rotate once and retry once', () async {
    await session.restore();
    server.denyFirst = true;
    final responses = await Future.wait(
      List.generate(8, (_) => session.get('me')),
    );
    expect(responses.every((r) => r is Map && r['locale'] == 'fr'), isTrue);
    expect(server.rotations, 2);
    expect(server.reads, 16);
    expect(store.secret, '2' * 64);
  });
  test(
    'logout drains in-flight refresh without restoring credentials',
    () async {
      await session.restore();
      server.denyFirst = true;
      server.hold = Completer();
      final pending = expectLater(
        session.get('me'),
        throwsA(Failure.unauthorized),
      );
      await server.rotationStarted.future;
      expect(server.rotations, 2);
      final leaving = session.logout();
      server.hold!.complete();
      await Future.wait([leaving, pending]);
      expect(store.secret, isNull);
      expect(session.state, SessionState.signedOut);
    },
  );
  test(
    'network failure allows retry and revoked refresh erases the session',
    () async {
      server.offline = true;
      await session.restore();
      expect(session.state, SessionState.unavailable);
      expect(store.secret, isNotNull);
      server.offline = false;
      await session.restore();
      server.revoked = true;
      await session.resume();
      expect(session.state, SessionState.signedOut);
      expect(store.secret, isNull);
    },
  );
  test(
    'missing cookie and storage failures keep protected routes locked',
    () async {
      server.malformed = true;
      await session.restore();
      expect(session.state, SessionState.unavailable);
      server.malformed = false;
      store.writeError = true;
      store.clearError = true;
      await session.restore();
      expect(session.state, SessionState.locked);
      store.clearError = false;
      await session.logout();
      expect(store.secret, isNull);
    },
  );
  Future<void> start(WidgetTester tester) async {
    store.secret = null;
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          clientProvider.overrideWithValue(server.client()),
        ],
        child: const CitizenPath(),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> tap(WidgetTester tester, String text) async {
    final item = find.text(text).last;
    await tester.ensureVisible(item);
    await tester.pumpAndSettle();
    await tester.tap(item);
    await tester.pumpAndSettle();
  }

  testWidgets('route protection, validation, offline retry, login and logout', (
    tester,
  ) async {
    await start(tester);
    final container = ProviderScope.containerOf(
      tester.element(find.byType(Scaffold)),
      listen: false,
    );
    container.read(routerProvider).go('/profile');
    await tester.pumpAndSettle();
    expect(find.text('Sign out'), findsNothing);
    await tap(tester, 'Sign in');
    await tap(tester, 'Sign in');
    expect(find.text('Enter a valid email address.'), findsOneWidget);
    await tester.enterText(find.byType(TextField).first, 'user@example.org');
    await tester.enterText(find.byType(TextField).last, 'correct password');
    server.offline = true;
    await tap(tester, 'Sign in');
    expect(find.textContaining('Could not reach'), findsOneWidget);
    server.offline = false;
    await tap(tester, 'Sign in');
    expect(find.text('Your toolkit'), findsOneWidget);
    await tap(tester, 'Profile');
    await tap(tester, 'Sign out');
    expect(find.text('Welcome to CitizenPath'), findsOneWidget);
    expect(store.secret, isNull);
  });
  testWidgets('registration, resend, verification, recovery and reset', (
    tester,
  ) async {
    await start(tester);
    await tap(tester, 'Get started');
    await tap(tester, 'French');
    await tap(tester, 'Créer un compte');
    await tester.enterText(find.byType(TextField).first, 'user@example.org');
    await tester.enterText(find.byType(TextField).last, 'correct password');
    await tap(tester, 'Créer un compte');
    expect(server.calls.last.data['locale'], 'fr');
    await tap(tester, 'English');
    await tap(tester, 'Resend verification');
    await tester.enterText(find.byType(TextField).last, 'correct password');
    await tap(tester, 'Resend verification');
    expect(server.calls.last.path, endsWith('/resend'));
    await tester.enterText(
      find.byType(TextField),
      'https://app.example.org/verify#token=${'v' * 43}',
    );
    await tap(tester, 'Verify email');
    expect(server.calls.last.data, {'token': 'v' * 43});
    await tap(tester, 'Forgot password?');
    await tap(tester, 'Send a reset link');
    await tester.enterText(find.byType(TextField).first, 'r' * 43);
    await tester.enterText(find.byType(TextField).last, 'replacement password');
    await tap(tester, 'Reset password');
    expect(server.calls.last.path, endsWith('/reset'));
    expect(find.textContaining('Password updated'), findsOneWidget);
  });

  test('revoked at startup and offline logout both clear storage', () async {
    server.revoked = true;
    await session.restore();
    expect(store.secret, isNull);
    expect(session.failure, Failure.unauthorized);
    server.revoked = false;
    await session.login('user@example.org', 'a long password');
    server.offline = true;
    await session.logout();
    expect(store.secret, isNull);
    expect(session.failure, Failure.offline);
  });
  testWidgets('French dark onboarding at double text scale on narrow Android', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(320, 568);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    tester.platformDispatcher.localesTestValue = [const Locale('fr')];
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await start(tester);
    await tap(tester, 'Commencer');
    await tap(tester, 'Créer un compte');
    expect(find.byType(TextField), findsNWidgets(2));
    expect(tester.takeException(), isNull);
  });
}
