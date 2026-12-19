import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app/application.dart';
import 'app/providers.dart';
import 'core/storage/display.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final display = await DisplayStore.load();
  runApp(
    ProviderScope(
      overrides: [displayProvider.overrideWithValue(display)],
      child: const CitizenPath(),
    ),
  );
}
