import 'package:material_ui/material_ui.dart';

abstract final class Space {
  static const xs = 4.0, sm = 8.0, md = 12.0, lg = 16.0, xl = 24.0, xxl = 32.0;
}

abstract final class Palette {
  static const pine = Color(0xff09594e), mint = Color(0xff89e1c9);
  static const ink = Color(0xff132f31), snow = Color(0xfff5f7f6);
  static const night = Color(0xff0d1c20), dusk = Color(0xff172a2e);
  static const maple = Color(0xffe4563f);
}

ThemeData citizenTheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;
  final scheme =
      ColorScheme.fromSeed(
        seedColor: Palette.pine,
        brightness: brightness,
      ).copyWith(
        primary: dark ? Palette.mint : Palette.pine,
        onPrimary: dark ? Palette.night : Colors.white,
        surface: dark ? Palette.dusk : Colors.white,
        onSurface: dark ? Palette.snow : Palette.ink,
        onSurfaceVariant: dark
            ? const Color(0xffb6c9c9)
            : const Color(0xff506466),
        outlineVariant: dark
            ? const Color(0xff36494c)
            : const Color(0xffdde6e4),
        primaryContainer: dark
            ? const Color(0xff194e46)
            : const Color(0xffd8f2e9),
      );
  final base = ThemeData(useMaterial3: true, colorScheme: scheme);
  final text = base.textTheme.apply(
    bodyColor: scheme.onSurface,
    displayColor: scheme.onSurface,
  );
  return base.copyWith(
    scaffoldBackgroundColor: dark ? Palette.night : Palette.snow,
    textTheme: text.copyWith(
      headlineLarge: text.headlineLarge!.copyWith(
        fontSize: 36,
        height: 1.08,
        fontWeight: FontWeight.w800,
        letterSpacing: -1.1,
      ),
      titleLarge: text.titleLarge!.copyWith(
        fontWeight: FontWeight.w700,
        letterSpacing: -.5,
      ),
      titleMedium: text.titleMedium!.copyWith(fontWeight: FontWeight.w700),
      bodyMedium: text.bodyMedium!.copyWith(
        height: 1.45,
        color: scheme.onSurfaceVariant,
      ),
      labelLarge: text.labelLarge!.copyWith(fontWeight: FontWeight.w700),
    ),
    dividerColor: scheme.outlineVariant,
    iconButtonTheme: const IconButtonThemeData(
      style: ButtonStyle(minimumSize: WidgetStatePropertyAll(Size.square(48))),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(48, 48),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
      ),
    ),
    inputDecorationTheme: InputDecorationThemeData(
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(16)),
      filled: true,
      fillColor: scheme.surface,
    ),
  );
}
