import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../app/destination.dart';
import '../../app/providers.dart';
import '../../design/landscape.dart';
import '../../design/theme.dart';
import '../../l10n/strings.dart';

class AppShell extends StatelessWidget {
  const AppShell({required this.current, required this.child, super.key});
  final Destination current;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final t = Strings.of(context)!;
    final width = MediaQuery.sizeOf(context).width;
    final wide = width >= 760;
    final page = Expanded(
      child: ListView(
        key: ValueKey(current),
        padding: EdgeInsets.symmetric(
          horizontal: width < 380 ? Space.lg : Space.xl,
        ),
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 650),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: Space.md),
                  const _Header(),
                  const SizedBox(height: Space.lg),
                  child,
                  Padding(
                    padding: const EdgeInsets.symmetric(
                      vertical: Space.xl,
                      horizontal: Space.md,
                    ),
                    child: Text(
                      t.disclaimer,
                      textAlign: TextAlign.center,
                      style: theme.textTheme.bodySmall!.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                        height: 1.5,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
    return Scaffold(
      body: SafeArea(
        bottom: wide,
        child: Row(
          children: [
            if (wide)
              SizedBox(
                width: 206,
                child: Material(
                  color: theme.colorScheme.surface,
                  child: ListView(
                    padding: const EdgeInsets.symmetric(
                      horizontal: Space.sm,
                      vertical: Space.xl,
                    ),
                    children: [
                      for (final d in Destination.values)
                        ListTile(
                          selected: d == current,
                          selectedTileColor: theme.colorScheme.primaryContainer,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16),
                          ),
                          leading: Icon(d == current ? d.activeIcon : d.icon),
                          title: Text(d.label(t)),
                          onTap: () => context.go(d.path),
                        ),
                    ],
                  ),
                ),
              ),
            page,
          ],
        ),
      ),
      bottomNavigationBar: wide ? null : _TabBar(current),
    );
  }
}

class _Header extends ConsumerWidget {
  const _Header();
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final dark = theme.brightness == Brightness.dark;
    final brand = Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        const TrailMark(),
        const SizedBox(width: Space.sm),
        Flexible(child: Text(t.brand, style: theme.textTheme.titleLarge)),
      ],
    );
    final tools = Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        TextButton(
          style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
          onPressed: () => ref
              .read(localeProvider.notifier)
              .toggle(Localizations.localeOf(context)),
          child: Text(t.languageCode, semanticsLabel: t.language),
        ),
        IconButton(
          tooltip: dark ? t.light : t.dark,
          onPressed: () =>
              ref.read(themeProvider.notifier).toggle(theme.brightness),
          icon: Icon(
            dark ? Icons.light_mode_outlined : Icons.dark_mode_outlined,
          ),
        ),
      ],
    );
    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [brand, tools],
    );
  }
}

class _TabBar extends StatelessWidget {
  const _TabBar(this.selected);
  final Destination selected;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final scale = MediaQuery.textScalerOf(context).scale(12);
    final iconsOnly =
        MediaQuery.sizeOf(context).width < scale * 26 || scale > 19;
    return Material(
      color: scheme.surface,
      child: SafeArea(
        top: false,
        child: Row(
          children: [
            for (final d in Destination.values)
              Expanded(
                child: Semantics(
                  selected: d == selected,
                  button: true,
                  label: d.label(t),
                  child: Tooltip(
                    message: d.label(t),
                    excludeFromSemantics: true,
                    child: InkWell(
                      onTap: () => context.go(d.path),
                      child: ExcludeSemantics(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            vertical: Space.sm,
                          ),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                alignment: Alignment.center,
                                width: 52,
                                height: 34,
                                decoration: BoxDecoration(
                                  borderRadius: BorderRadius.circular(18),
                                  color: d == selected
                                      ? scheme.primaryContainer
                                      : null,
                                ),
                                child: Icon(
                                  d == selected ? d.activeIcon : d.icon,
                                  color: d == selected
                                      ? scheme.primary
                                      : scheme.onSurfaceVariant,
                                ),
                              ),
                              if (!iconsOnly) ...[
                                const SizedBox(height: Space.xs),
                                Text(
                                  d.label(t),
                                  style: theme.textTheme.labelMedium!.copyWith(
                                    fontWeight: d == selected
                                        ? FontWeight.w700
                                        : FontWeight.w500,
                                    color: d == selected
                                        ? scheme.primary
                                        : scheme.onSurfaceVariant,
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
