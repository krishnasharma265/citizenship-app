import 'package:citizenpath/app/application.dart';
import 'package:citizenpath/app/providers.dart';
import 'package:citizenpath/core/network/client.dart';
import 'package:citizenpath/core/storage/display.dart';
import 'package:citizenpath/features/guidance/repository.dart';
import 'package:citizenpath/features/learning/state.dart';
import 'package:citizenpath/features/profile/repository.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'auth_fixture.dart';
import 'profile_fixture.dart';

void main() {
  late IdentityServer api;
  late MemoryStore store;
  final saved = <String, String>{};
  final urls = <String>[];
  setUp(() {
    api = IdentityServer();
    api.profile.jwt = true;
    store = MemoryStore('a' * 64);
    saved.clear();
    urls.clear();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(platformChannel, (call) async {
          if (call.method == 'read') return saved;
          if (call.method == 'save') {
            saved[call.arguments['key']] = call.arguments['value'];
            return true;
          }
          if (call.method == 'official') {
            urls.add(call.arguments as String);
            return true;
          }
          return null;
        });
  });
  Future<void> launch(WidgetTester tester, {bool guest = false}) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.reset);
    if (guest) store.secret = null;
    final display = await DisplayStore.load();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          clientProvider.overrideWithValue(api.client()),
          tokenStoreProvider.overrideWithValue(store),
          displayProvider.overrideWithValue(display),
        ],
        child: const CitizenPath(),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> tap(WidgetTester tester, String label) async {
    final target = find.text(label).last;
    await tester.ensureVisible(target);
    await tester.pumpAndSettle();
    await tester.tap(target);
    await tester.pumpAndSettle();
  }

  Future<void> profile(WidgetTester tester) async {
    await launch(tester);
    await tap(tester, 'Profile');
  }

  ProviderContainer scope(WidgetTester tester) => ProviderScope.containerOf(
    tester.element(find.byType(Scaffold)),
    listen: false,
  );
  testWidgets('versioned account edit and conflict preserves server state', (
    tester,
  ) async {
    await profile(tester);
    expect(find.text('Active account'), findsOneWidget);
    await tap(tester, 'English');
    await tap(tester, 'Not selected');
    await tap(tester, 'QC');
    await tap(tester, 'Save account preferences');
    final write = api.calls.singleWhere((r) => r.method == 'PATCH');
    expect(write.headers['If-Match'], '"2"');
    expect(write.headers['Origin'], 'https://app.example.org');
    expect(write.headers['X-CSRF-Token'], 'c' * 48);
    expect(write.data, {'locale': 'en', 'region': 'QC'});
    api.profile.conflict = true;
    await tap(tester, 'French');
    await tap(tester, 'Save account preferences');
    expect(find.textContaining('changed elsewhere'), findsOneWidget);
    expect(api.profile.locale, 'en');
  });
  testWidgets(
    'device display settings persist across fresh scope and respect system theme',
    (tester) async {
      await profile(tester);
      await tap(tester, 'Dark');
      await tap(tester, 'Prefer bold text');
      await tap(tester, 'Français');
      expect(saved, {'locale': 'fr', 'theme': 'dark', 'bold': 'true'});
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pumpAndSettle();
      await launch(tester);
      expect(find.text('Accueil'), findsOneWidget);
      expect(scope(tester).read(themeProvider), ThemeMode.dark);
      expect(scope(tester).read(boldProvider), isTrue);
      await tap(tester, 'Profil');
      await tap(tester, 'Système');
      expect(saved['theme'], 'system');
    },
  );
  testWidgets(
    'password recovery, individual session revoke and current session cleanup',
    (tester) async {
      await profile(tester);
      await tap(tester, 'Account security');
      expect(find.text('This session'), findsOneWidget);
      await tester.enterText(find.byType(TextField), 'learner@example.org');
      await tap(tester, 'Send a reset link');
      expect(api.calls.last.path, endsWith('/auth/recovery'));
      await tap(tester, 'Revoke session');
      await tap(tester, 'Revoke session');
      expect(api.profile.sessions, [ProfileFixture.current]);
      expect(store.secret, isNotNull);
      await tap(tester, 'Revoke session');
      await tap(tester, 'Revoke session');
      expect(store.secret, isNull);
      expect(find.text('Welcome to CitizenPath'), findsOneWidget);
    },
  );
  testWidgets('listed sessions end in order with current last', (tester) async {
    await profile(tester);
    await tap(tester, 'Account security');
    for (var i = 0; i < 2; i++) {
      await tap(tester, 'Sign out of all listed sessions');
    }
    expect(
      api.calls
          .where((r) => r.method == 'DELETE')
          .map((r) => r.uri.pathSegments.last),
      [ProfileFixture.other, ProfileFixture.current],
    );
    expect(store.secret, isNull);
  });
  testWidgets(
    'fresh proof and confirmation required, 401 never replays deletion, acceptance clears account',
    (tester) async {
      await profile(tester);
      final container = scope(tester);
      final owner = container.read(generationProvider);
      await tap(tester, 'Account deletion');
      expect(
        tester.widget<FilledButton>(find.byType(FilledButton).last).onPressed,
        isNull,
      );
      Future<void> attempt(String proof) async {
        await tester.enterText(find.byType(TextField).first, proof);
        await tap(
          tester,
          'I understand that I will lose my account and learning history.',
        );
        await tap(tester, 'Delete account');
        await tap(tester, 'Confirm permanent deletion');
      }

      await attempt('bad');
      expect(
        find.textContaining('Check your current password'),
        findsOneWidget,
      );
      expect(api.calls.where((r) => r.method == 'DELETE'), hasLength(1));
      expect(container.read(generationProvider), owner);
      await attempt('fresh proof');
      expect(api.calls.where((r) => r.method == 'DELETE'), hasLength(2));
      expect(find.textContaining('Account closed.'), findsOneWidget);
      expect(container.read(generationProvider), isNull);
      expect(
        container.read(profileRepositoryProvider).load(),
        throwsA(Failure.unauthorized),
      );
      expect(container.read(historyProvider).done, isEmpty);
      expect(store.secret, isNull);
    },
  );
  testWidgets('network error and expired session block private profile', (
    tester,
  ) async {
    await launch(tester);
    api.offline = true;
    await tap(tester, 'Profile');
    expect(find.textContaining('Could not reach'), findsWidgets);
    api.offline = false;
    api.revoked = true;
    await tap(tester, 'Try again');
    expect(store.secret, isNull);
    expect(find.text('Active account'), findsNothing);
  });
  testWidgets(
    'guest guidance, temporary checklist and confirmed external handoff',
    (tester) async {
      await launch(tester, guest: true);
      await tap(tester, 'Canadian citizenship journey');
      await tap(tester, 'Test guide');
      expect(find.text('Test disclaimer'), findsOneWidget);
      expect(api.calls.last.queryParameters['revision'], 2);
      await tap(tester, 'Sample document');
      expect(
        tester.widget<CheckboxListTile>(find.byType(CheckboxListTile)).value,
        isTrue,
      );
      await tap(tester, 'Open official website\nircc.canada.ca');
      expect(urls, isEmpty);
      await tap(tester, 'Open official website');
      expect(urls, ['https://ircc.canada.ca/']);
      expect(
        api.calls.where((r) => r.headers.containsKey('Authorization')),
        isEmpty,
      );
      api.profile.withdrawn = true;
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pumpAndSettle();
      expect(find.text('Sample document'), findsNothing);
      expect(find.textContaining('This guide or one'), findsOneWidget);
    },
  );
  for (final scenario in ['expired', 'empty', 'source', 'withdrawn']) {
    testWidgets('guidance fails closed for $scenario', (tester) async {
      await launch(tester, guest: true);
      api.profile.empty = scenario == 'empty';
      await tap(tester, 'Canadian citizenship journey');
      if (scenario == 'empty') {
        expect(find.textContaining('No published guidance'), findsOneWidget);
      } else {
        api.profile.expired = scenario == 'expired';
        api.profile.invalidSource = scenario == 'source';
        api.profile.withdrawn = scenario == 'withdrawn';
        await tap(tester, 'Test guide');
        expect(find.textContaining('This guide or one'), findsOneWidget);
      }
      expect(find.text('Sample document'), findsNothing);
    });
  }
  testWidgets(
    'guest legal drafts and French guidance remain accessible at 2x',
    (tester) async {
      await launch(tester, guest: true);
      await tap(tester, 'Privacy and legal information');
      expect(find.textContaining('Draft for review'), findsOneWidget);
      await tap(tester, 'Privacy information');
      expect(find.textContaining('Signing in connects'), findsOneWidget);
      await tap(tester, 'Canadian citizenship journey');
      await tap(tester, 'FR');
      await tap(tester, 'Guide fictif');
      tester.view.physicalSize = const Size(320, 568);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Exemple de document'));
      await tester.pumpAndSettle();
      expect(find.bySemanticsLabel('Exemple de document'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
  test('reject deceptive, nonofficial and insecure URLs', () {
    for (final url in [
      'http://www.canada.ca',
      'https://www.canada.ca.evil.test',
      'https://x@www.canada.ca',
      'https://www.canada.ca:443',
      'https://www.canada.ca\\@evil.test',
      'https://www.canada.ca%2Fevil',
      'file:///tmp/file',
    ]) {
      expect(() => official(url), throwsA(Failure.missing));
    }
  });

  testWidgets(
    'French profile and security at 2x text, cancellation keeps account',
    (tester) async {
      await profile(tester);
      await tap(tester, 'FR');
      tester.view.physicalSize = const Size(320, 568);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await tester.pumpAndSettle();
      expect(find.text('Mon compte'), findsOneWidget);
      await tap(tester, 'Sécurité du compte');
      expect(find.text('Sessions actives'), findsOneWidget);
      await tap(tester, 'Révoquer la session');
      await tap(tester, 'Annuler');
      expect(api.calls.where((r) => r.method == 'DELETE'), isEmpty);
      expect(store.secret, isNotNull);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('guidance retry after network loss and withdrawal at handoff', (
    tester,
  ) async {
    await launch(tester, guest: true);
    api.offline = true;
    await tap(tester, 'Canadian citizenship journey');
    expect(find.textContaining('Could not reach'), findsOneWidget);
    api.offline = false;
    await tap(tester, 'Try again');
    await tap(tester, 'Test guide');
    await tap(tester, 'Open official website\nwww.canada.ca');
    api.profile.withdrawn = true;
    await tap(tester, 'Open official website');
    expect(urls, isEmpty);
    expect(find.text('Sample document'), findsNothing);
  });
}
