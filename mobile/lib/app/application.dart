import '../features/guidance/repository.dart';
import '../features/profile/repository.dart';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../design/components.dart';
import '../design/landscape.dart';
import '../design/theme.dart';
import '../features/learning/state.dart';
import '../l10n/strings.dart';
import 'providers.dart';
import 'router.dart';

class CitizenPath extends ConsumerStatefulWidget {
  const CitizenPath({super.key});
  @override
  ConsumerState<CitizenPath> createState() => _AppState();
}

class _AppState extends ConsumerState<CitizenPath> {
  late final AppLifecycleListener lifecycle;
  @override
  void dispose() {
    lifecycle.dispose();
    super.dispose();
  }

  bool _initialized = false;

  @override
  void initState() {
    super.initState();
    lifecycle = AppLifecycleListener(
      onResume: () {
        if (_initialized && ref.read(configProvider) != null) {
          ref.read(sessionProvider).resume();
          ref.invalidate(readingProvider);
          ref.invalidate(guidesProvider);
          ref.invalidate(guideProvider);
          ref.invalidate(sessionsProvider);
          ref.invalidate(accountProvider);
        }
      },
    );
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) setState(() => _initialized = true);
    });
  }

  @override
  Widget build(BuildContext context) {
    final language = ref.watch(localeProvider);
    final mode = ref.watch(themeProvider);
    final light = citizenTheme(Brightness.light);
    final dark = citizenTheme(Brightness.dark);
    final ready = _initialized && ref.watch(configProvider) != null;
    if (!ready) {
      return MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: light,
        darkTheme: dark,
        themeMode: mode,
        locale: language,
        supportedLocales: Strings.supportedLocales,
        localizationsDelegates: Strings.localizationsDelegates,
        home: Builder(
          builder: (context) {
            final t = Strings.of(context)!;
            return Scaffold(
              body: SafeArea(
                child: Center(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(Space.xl),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const TrailMark(size: 80),
                        Text(
                          t.brand,
                          style: Theme.of(context).textTheme.headlineLarge,
                        ),
                        const SizedBox(height: Space.xl),
                        if (_initialized)
                          ErrorState(t.configError)
                        else
                          LoadingState(t.start),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      );
    }
    final bold = ref.watch(boldProvider);
    return MaterialApp.router(
      builder: (context, child) => bold
          ? MediaQuery(
              data: MediaQuery.of(context).copyWith(boldText: true),
              child: child!,
            )
          : child!,
      debugShowCheckedModeBanner: false,
      theme: light,
      darkTheme: dark,
      themeMode: mode,
      locale: language,
      supportedLocales: Strings.supportedLocales,
      localizationsDelegates: Strings.localizationsDelegates,
      onGenerateTitle: (context) => Strings.of(context)!.brand,
      routerConfig: ref.watch(routerProvider),
    );
  }
}
