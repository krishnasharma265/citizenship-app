import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../../app/destination.dart';
import '../../design/components.dart';
import '../../design/landscape.dart';
import '../../design/theme.dart';
import '../../l10n/strings.dart';
import '../learning/state.dart';
import 'dashboard.dart';

class Home extends ConsumerWidget {
  const Home({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final large = MediaQuery.textScalerOf(context).scale(16) > 18;
    final report = ref.watch(dashboardProvider).asData?.value;
    final entries = [
      (
        Destination.test,
        t.practiceLink,
        t.practiceHint,
        const Color(0xffd9f1e7),
        Palette.pine,
        '/test?mode=practice',
      ),
      (
        Destination.test,
        t.mockLink,
        t.mockHint,
        const Color(0xffffe7d9),
        const Color(0xffa23c20),
        '/test?mode=mock',
      ),
      (
        Destination.progress,
        t.progressTitle,
        t.progressHint,
        const Color(0xffe6e7fa),
        const Color(0xff5047a4),
        Destination.progress.path,
      ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(26),
          child: CustomPaint(
            painter: const LakeScene(),
            child: ColoredBox(
              color: large ? const Color(0x92082f34) : Colors.transparent,
              child: Padding(
                padding: const EdgeInsets.all(Space.xl),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      report == null
                          ? t.eyebrow
                          : report.days.isEmpty
                          ? t.firstStudy
                          : t.returning,
                      style: theme.textTheme.labelSmall!.copyWith(
                        color: const Color(0xffc2f0df),
                        letterSpacing: 1.6,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: Space.md),
                    Semantics(
                      header: true,
                      child: Text(
                        t.hero,
                        style: theme.textTheme.headlineLarge!.copyWith(
                          color: Colors.white,
                        ),
                      ),
                    ),
                    const SizedBox(height: Space.xl),
                    ActionButton(
                      t.explore,
                      inverse: true,
                      onPressed: () => context.go(Destination.study.path),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
        const Overview(),
        const SizedBox(height: Space.xl),
        Semantics(
          header: true,
          child: Text(t.toolkit, style: theme.textTheme.titleLarge),
        ),
        const SizedBox(height: Space.md),
        Panel(
          child: Column(
            children: [
              for (final entry in entries) ...[
                if (entry != entries.first)
                  Divider(height: 1, indent: 80, color: theme.dividerColor),
                InkWell(
                  onTap: () => context.go(entry.$6),
                  child: Semantics(
                    button: true,
                    child: Padding(
                      padding: const EdgeInsets.all(Space.lg),
                      child: Row(
                        children: [
                          Container(
                            width: 46,
                            height: 46,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(
                              color: entry.$4,
                              borderRadius: BorderRadius.circular(15),
                            ),
                            child: Icon(entry.$1.icon, color: entry.$5),
                          ),
                          const SizedBox(width: Space.lg),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  entry.$2,
                                  style: theme.textTheme.titleMedium,
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  entry.$3,
                                  style: theme.textTheme.bodyMedium,
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: Space.sm),
                          Icon(
                            Icons.chevron_right_rounded,
                            color: theme.colorScheme.onSurfaceVariant,
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }
}
