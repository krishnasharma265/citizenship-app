import '../core/storage/display.dart';
import '../features/auth/session.dart';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../core/config/app_config.dart';
import '../core/network/client.dart';
import '../core/storage/token_store.dart';

// Providers are immutable definitions. All instances belong to the enclosing scope.
final configProvider = Provider<AppConfig?>((ref) {
  try {
    return AppConfig.fromBuild();
  } on FormatException {
    return null;
  }
});
final clientProvider = Provider<ApiClient>((ref) {
  final client = ApiClient(ref.watch(configProvider)!);
  ref.onDispose(client.close);
  return client;
});
final tokenStoreProvider = Provider<TokenStore>((ref) {
  final config = ref.watch(configProvider)!;
  return SecureTokenStore(
    const FlutterSecureStorage(
      iOptions: IOSOptions(
        accessibility: KeychainAccessibility.unlocked_this_device,
      ),
    ),
    '${config.environment.name}.${config.origin.origin}',
  );
});

final displayProvider = Provider<DisplayStore?>((_) => null);
final displayErrorProvider = NotifierProvider<DisplayError, bool>(
  DisplayError.new,
);

class DisplayError extends Notifier<bool> {
  @override
  bool build() => ref.watch(displayProvider)?.failed ?? false;
  Future<void> persist(String key, String value) async {
    try {
      await ref.read(displayProvider)?.save(key, value);
    } catch (_) {
      if (ref.mounted) state = true;
    }
  }
}

final boldProvider = NotifierProvider<BoldChoice, bool>(BoldChoice.new);

class BoldChoice extends Notifier<bool> {
  @override
  bool build() => ref.watch(displayProvider)?.values['bold'] == 'true';
  void set(bool value) {
    state = value;
    ref.read(displayErrorProvider.notifier).persist('bold', value.toString());
  }
}

final themeProvider = NotifierProvider<ThemeChoice, ThemeMode>(ThemeChoice.new);
final localeProvider = NotifierProvider<LanguageChoice, Locale?>(
  LanguageChoice.new,
);

class ThemeChoice extends Notifier<ThemeMode> {
  @override
  ThemeMode build() {
    final name = ref.watch(displayProvider)?.values['theme'];
    return ThemeMode.values.where((m) => m.name == name).firstOrNull ??
        ThemeMode.system;
  }

  void set(ThemeMode mode) {
    state = mode;
    ref.read(displayErrorProvider.notifier).persist('theme', mode.name);
  }

  void toggle(Brightness current) {
    set(current == Brightness.light ? ThemeMode.dark : ThemeMode.light);
  }
}

class LanguageChoice extends Notifier<Locale?> {
  @override
  Locale? build() {
    final code = ref.watch(displayProvider)?.values['locale'];
    return code == 'fr' || code == 'en' ? Locale(code!) : null;
  }

  void set(String code) {
    state = Locale(code);
    ref.read(displayErrorProvider.notifier).persist('locale', code);
  }

  void toggle(Locale current) {
    set(current.languageCode == 'fr' ? 'en' : 'fr');
  }
}

final sessionProvider = Provider<Session>((ref) {
  final session = Session(
    ref.watch(clientProvider),
    ref.watch(tokenStoreProvider),
  );
  ref.onDispose(session.dispose);
  session.restore();
  return session;
});
