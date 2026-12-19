import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/features/practice/run.dart';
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

  Future<void> setup(WidgetTester tester, {bool guest = false}) async {
    await launch(tester, guest: guest);
    await tap(tester, guest ? 'Practise as a guest' : 'Test');
    await tester.enterText(find.byType(TextField), '2');
  }

  Future<void> start(WidgetTester tester, {bool guest = false}) async {
    await setup(tester, guest: guest);
    await tap(tester, 'Start practice');
  }

  testWidgets(
    'configuration, grading, duplicate prevention, progress and summary',
    (tester) async {
      await setup(tester);
      await tap(tester, 'By topic');
      await tap(tester, 'Example chapter');
      await tap(tester, 'Example topic');
      await tap(tester, 'Intermediate');
      await tap(tester, 'Start practice');
      final create = server.calls.singleWhere(
        (c) => c.path.endsWith('/practice/sessions'),
      );
      expect(create.data, {
        'locale': 'en',
        'length': 2,
        'chapter': 'one',
        'topic': 'two',
        'difficulty': 'intermediate',
      });
      expect(create.headers['Authorization'], 'Bearer access1');
      expect(create.headers['Origin'], 'https://app.example.org');
      expect(create.headers['X-CSRF-Token'], 'c' * 48);
      expect(create.headers.containsKey('X-Practice-Token'), isFalse);
      expect(find.text('Question 1 of 2'), findsOneWidget);
      expect(find.text('Test explanation'), findsNothing);
      await tap(tester, 'A');
      expect(
        tester.getSemantics(find.bySemanticsLabel('A')),
        matchesSemantics(
          label: 'A',
          hasCheckedState: true,
          isChecked: true,
          isInMutuallyExclusiveGroup: true,
          hasEnabledState: true,
          isEnabled: true,
          hasTapAction: true,
        ),
      );
      final run = ProviderScope.containerOf(
        tester.element(find.byType(Scaffold)),
        listen: false,
      ).read(runProvider);
      final pending = run.submit();
      await run.submit();
      await tester.pumpAndSettle();
      await pending;
      expect(
        server.calls.where((r) => r.path.endsWith('/practice/answers')),
        hasLength(1),
      );
      expect(find.text('Correct'), findsOneWidget);
      expect(find.text('Test explanation'), findsOneWidget);
      expect(find.text('Test reference'), findsOneWidget);
      await tap(tester, 'Next question');
      expect(find.text('True or false'), findsOneWidget);
      await tap(tester, 'False');
      await tap(tester, 'Submit answer');
      expect(find.text('Incorrect'), findsOneWidget);
      expect(find.text('True'), findsOneWidget);
      await tap(tester, 'View summary');
      expect(find.text('1 correct out of 2 answered'), findsOneWidget);
      await tap(tester, 'Home');
      expect(
        server.calls.where((r) => r.path.endsWith('/me/progress')),
        hasLength(2),
      );
    },
  );

  testWidgets(
    'lost guest response freezes choice and retries exact same submission',
    (tester) async {
      await start(tester, guest: true);
      server.practice.lost = true;
      await tap(tester, 'A');
      await tap(tester, 'Submit answer');
      final calls = server.calls.where(
        (r) => r.path.endsWith('/practice/answers'),
      );
      expect(calls, hasLength(1));
      await tap(tester, 'B');
      await tap(tester, 'Retry the same answer');
      expect(calls, hasLength(2));
      expect(calls.first.data, calls.last.data);
      final key = calls.first.headers['Idempotency-Key'];
      expect(
        key,
        matches(
          RegExp(
            r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$',
          ),
        ),
      );
      expect(calls.last.headers['Idempotency-Key'], key);
      expect(server.practice.answered, 1);
      await tap(tester, 'Next question');
      expect(server.calls.last.headers['X-Practice-Token'], 'g' * 43);
      expect(calls.first.headers['X-Practice-Token'], 'g' * 43);
      expect(
        server.calls.any(
          (r) =>
              r.headers.containsKey('Authorization') || r.path.contains('/me/'),
        ),
        isFalse,
      );
      await tester.pump(const Duration(hours: 2));
      await tester.pumpAndSettle();
      expect(find.textContaining('session has expired'), findsOneWidget);
    },
  );
  testWidgets('history resumes server turn and aggregates prior results', (
    tester,
  ) async {
    server.practice.answered = 1;
    await launch(tester);
    await tap(tester, 'Test');
    await tap(tester, 'Practice history');
    expect(find.text('1 of 2 answered'), findsOneWidget);
    await tap(tester, 'Resume');
    expect(find.text('Question 2 of 2'), findsOneWidget);
    await tap(tester, 'False');
    await tap(tester, 'Submit answer');
    await tap(tester, 'View summary');
    expect(find.text('1 correct out of 2 answered'), findsOneWidget);
    expect(
      server.calls.where((r) => r.path.endsWith('/practice/sessions')),
      isEmpty,
    );
  });
  testWidgets(
    'chapter filter, invalid count, empty inventory and explicit start only',
    (tester) async {
      await setup(tester);
      await tap(tester, 'By chapter');
      await tap(tester, 'Example chapter');
      await tester.enterText(find.byType(TextField), '51');
      await tap(tester, 'Start practice');
      expect(
        server.calls.where((r) => r.path.endsWith('/practice/sessions')),
        isEmpty,
      );
      server.practice.empty = true;
      await tester.enterText(find.byType(TextField), '1');
      await tap(tester, 'Start practice');
      expect(find.textContaining('enough published questions'), findsOneWidget);
      final call = server.calls.singleWhere(
        (r) => r.path.endsWith('/practice/sessions'),
      );
      expect(call.data, {'locale': 'en', 'length': 1, 'chapter': 'one'});
      server.offline = true;
      await tap(tester, 'Start practice');
      expect(find.textContaining('reached the server'), findsOneWidget);
    },
  );
  for (final mode in ['revoked', 'withdrawn', 'conflict', 'expired']) {
    testWidgets('$mode clears the active question safely', (tester) async {
      await start(tester, guest: mode == 'expired');
      server.revoked = mode == 'revoked';
      server.practice.withdrawn = mode == 'withdrawn';
      server.practice.expired = mode == 'expired';
      server.practice.conflict = mode == 'conflict';
      await tap(tester, 'A');
      await tap(tester, 'Submit answer');
      expect(find.text('Pick a letter'), findsNothing);
      expect(find.text('Test explanation'), findsNothing);
      expect(
        find.textContaining(switch (mode) {
          'revoked' => 'session ended',
          'withdrawn' => 'sources is no longer',
          'conflict' => 'session changed',
          _ => 'session has expired',
        }),
        findsOneWidget,
      );
      if (mode == 'revoked') {
        expect(store.secret, isNull);
        expect(
          server.calls.any((r) => r.headers.containsKey('X-Practice-Token')),
          isFalse,
        );
      }
    });
  }
  testWidgets(
    'French dark guest practice with enlarged text and labelled targets',
    (tester) async {
      await launch(tester, guest: true);
      await tap(tester, 'Français');
      await tap(tester, 'S’entraîner sans compte');
      await tester.enterText(find.byType(TextField), '2');
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
      tester.view.physicalSize = const Size(320, 568);
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await tester.pumpAndSettle();
      await tap(tester, 'Commencer');
      expect(find.text('Choisissez une lettre'), findsOneWidget);
      await tap(tester, 'A');
      await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
      await tap(tester, 'Valider la réponse');
      expect(find.text('Explication de test'), findsOneWidget);
      await tap(tester, 'Question suivante');
      expect(find.text('Vrai ou faux'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'tab return checks current turn and cannot post a withdrawn prompt',
    (tester) async {
      await start(tester);
      await tap(tester, 'A');
      await tap(tester, 'Study');
      server.practice.withdrawn = true;
      await tap(tester, 'Test');
      expect(find.textContaining('no longer available'), findsOneWidget);
      expect(
        server.calls.where((c) => c.path.endsWith('/practice/answers')),
        isEmpty,
      );
    },
  );

  testWidgets(
    'a rejected session start renews the bearer without repeating creation',
    (tester) async {
      await setup(tester);
      server.practice.rejectStart = true;
      await tap(tester, 'Start practice');
      expect(server.rotations, 2);
      expect(
        server.calls.where((c) => c.path.endsWith('/practice/sessions')),
        hasLength(1),
      );
      expect(find.textContaining('separate session'), findsOneWidget);
    },
  );
}
