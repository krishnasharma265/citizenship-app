import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/features/learning/state.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'auth_fixture.dart';

void main() {
  late IdentityServer server;
  late MemoryStore store;
  setUp(() {
    server = IdentityServer();
    server.learning.empty = false;
    store = MemoryStore('a' * 64);
  });
  Future<void> launch(WidgetTester tester, {bool guest = false}) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.reset);
    if (guest) store.secret = null;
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

  Future<void> tap(WidgetTester tester, String label) async {
    final item = find.text(label).last;
    await tester.ensureVisible(item);
    await tester.pumpAndSettle();
    await tester.tap(item);
    await tester.pumpAndSettle();
  }

  Future<void> open(WidgetTester tester) async {
    await tap(tester, 'Study');
    await tap(tester, 'Unfinished');
    await tap(tester, 'Example chapter');
    await tap(tester, 'Example topic');
    await tap(tester, 'First lesson');
  }

  testWidgets(
    'dashboard, chapter, topic, exact source and completion synchronize',
    (tester) async {
      await launch(tester);
      expect(find.text('Welcome back'), findsOneWidget);
      expect(find.text('4 days'), findsOneWidget);
      expect(find.text('Example concept'), findsOneWidget);
      expect(find.text('Activities: 3 · Lessons: 0'), findsOneWidget);
      await open(tester);
      expect(find.text('Sample paragraph'), findsOneWidget);
      expect(find.text('Reference'), findsOneWidget);
      final reference = server.calls.singleWhere(
        (r) => r.path.endsWith('/references/ref'),
      );
      expect(reference.queryParameters['revision'], 1);
      expect(
        server.calls.where((r) => r.path.endsWith('/learning/chapter')),
        hasLength(1),
      );
      await tap(tester, 'Mark as complete');
      expect(find.text('Completed'), findsOneWidget);
      final put = server.calls.singleWhere((r) => r.method == 'PUT');
      expect(
        put.path,
        endsWith('/me/completions/00000000-0000-4000-8000-000000000001'),
      );
      expect(put.headers['Origin'], 'https://app.example.org');
      expect(put.headers['X-CSRF-Token'], 'c' * 48);
      expect(put.headers['Authorization'], 'Bearer access1');
      expect(put.headers['Cookie'], isNot(contains('refresh')));
      await tap(tester, 'Next lesson');
      expect(find.text('Another lesson'), findsOneWidget);
      await tap(tester, 'Home');
      expect(find.text('50%'), findsOneWidget);
      expect(find.text('Another lesson'), findsOneWidget);
      expect(find.text('1 of 2 lessons complete'), findsNWidgets(2));
    },
  );
  testWidgets('guest French reading and local search send no credentials', (
    tester,
  ) async {
    await launch(tester, guest: true);
    await tap(tester, 'Browse lessons as a guest');
    await tap(tester, 'FR');
    await tap(tester, 'Chapitre exemple');
    await tap(tester, 'Thème exemple');
    await tester.enterText(find.byType(TextField), 'prem');
    await tester.pumpAndSettle();
    expect(find.text('Autre leçon'), findsNothing);
    await tap(tester, 'Première leçon');
    expect(find.text('Texte exemple'), findsOneWidget);
    expect(find.text('Marquer comme terminée'), findsNothing);
    expect(
      server.calls.every(
        (r) =>
            !r.headers.containsKey('Authorization') && !r.path.contains('/me/'),
      ),
      isTrue,
    );
  });
  for (final mode in ['withdrawn', 'expired', 'removed on save']) {
    testWidgets('$mode hides lesson body', (tester) async {
      await launch(tester);
      server.learning.withdrawn = mode == 'withdrawn';
      server.learning.expired = mode == 'expired';
      await open(tester);
      if (mode == 'removed on save') {
        server.learning.removedOnSave = true;
        await tap(tester, 'Mark as complete');
      }
      expect(find.textContaining('no longer available'), findsOneWidget);
      expect(find.text('Sample paragraph'), findsNothing);
    });
  }
  testWidgets('offline catalogue retries to empty inventory', (tester) async {
    await launch(tester, guest: true);
    server.offline = true;
    await tap(tester, 'Browse lessons as a guest');
    expect(find.textContaining('Could not reach'), findsOneWidget);
    server.offline = false;
    server.learning.empty = true;
    await tap(tester, 'Try again');
    expect(find.textContaining('No published material'), findsOneWidget);
  });
  testWidgets('expired session clears protected dashboard', (tester) async {
    await launch(tester);
    final container = ProviderScope.containerOf(
      tester.element(find.byType(Scaffold)),
      listen: false,
    );
    server.revoked = true;
    container.invalidate(dashboardProvider);
    await tester.pumpAndSettle();
    expect(store.secret, isNull);
    expect(find.text('Your session ended. Sign in again.'), findsOneWidget);
    expect(find.text('Example concept'), findsNothing);
  });

  testWidgets(
    'completion refreshes once and a new login has no previous reading history',
    (tester) async {
      await launch(tester);
      await open(tester);
      server.learning.rejectFirstAccess = true;
      await tap(tester, 'Mark as complete');
      expect(server.rotations, 2);
      expect(server.calls.where((r) => r.method == 'PUT'), hasLength(2));
      expect(find.text('Completed'), findsOneWidget);
      await tap(tester, 'Profile');
      await tap(tester, 'Sign out');
      server.learning.completed = false;
      await tap(tester, 'Sign in');
      await tester.enterText(
        find.byType(TextField).first,
        'another@example.org',
      );
      await tester.enterText(find.byType(TextField).last, 'another password');
      await tap(tester, 'Sign in');
      expect(find.text('0%'), findsOneWidget);
      await open(tester);
      expect(find.text('Mark as complete'), findsOneWidget);
    },
  );
  testWidgets('narrow double-size dark French lesson revalidates on resume', (
    tester,
  ) async {
    await launch(tester);
    await open(tester);
    await tap(tester, 'FR');
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    tester.view.physicalSize = const Size(320, 568);
    await tester.pumpAndSettle();
    expect(find.text('Texte exemple'), findsOneWidget);
    expect(tester.takeException(), isNull);
    server.learning.withdrawn = true;
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pumpAndSettle();
    expect(find.text('Texte exemple'), findsNothing);
    expect(find.textContaining('plus disponible'), findsOneWidget);
  });
}
