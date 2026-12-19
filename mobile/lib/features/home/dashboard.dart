import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:intl/intl.dart';

import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../learning/repository.dart';
import '../learning/state.dart';
import '../learning/study.dart';

String _percent(num value, String locale) => (NumberFormat.percentPattern(
  locale,
)..maximumFractionDigits = 2).format(value / 100);

class Overview extends ConsumerWidget {
  const Overview({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final locale = Localizations.localeOf(context).languageCode;
    final chapterList = catalogueProvider((
      level: Level.chapter,
      parent: null,
      locale: locale,
    ));
    final chapterCounts = countsProvider(Level.chapter);
    final dashboard = ref.watch(dashboardProvider);
    final chapters = ref.watch(chapterList);
    final counts = ref.watch(chapterCounts);
    final history = ref.watch(historyProvider);
    final place = history.last;
    final currentTitle =
        place == null || history.done.contains(place.lesson.pin)
        ? null
        : ref
              .watch(
                catalogueProvider((
                  level: Level.lesson,
                  parent: place.topic,
                  locale: locale,
                )),
              )
              .asData
              ?.value
              .where((item) => item.pin == place.lesson.pin)
              .firstOrNull
              ?.title;
    Widget heading(String label) => Padding(
      padding: const EdgeInsets.only(top: 24, bottom: 12),
      child: Semantics(
        header: true,
        child: Text(label, style: theme.textTheme.titleLarge),
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(child: Text(t.window, style: theme.textTheme.labelLarge)),
            IconButton(
              tooltip: t.refreshData,
              onPressed: () {
                ref.invalidate(dashboardProvider);
                ref.invalidate(chapterList);
                ref.invalidate(chapterCounts);
              },
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        loadView(t, dashboard, () => ref.invalidate(dashboardProvider), (
          report,
        ) {
          final overall = report.overall;
          return Panel(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(t.progressTitle, style: theme.textTheme.titleLarge),
                  gap,
                  if (overall.percent != null) ...[
                    Text(
                      _percent(overall.percent!, locale),
                      style: theme.textTheme.headlineLarge!.copyWith(
                        color: theme.colorScheme.primary,
                      ),
                    ),
                    const SizedBox(height: 8),
                    LinearProgressIndicator(
                      value: overall.percent! / 100,
                      minHeight: 9,
                      borderRadius: BorderRadius.circular(12),
                      semanticsLabel: t.progressTitle,
                    ),
                    gap,
                    Text(t.lessonCount(overall.completed, overall.total)),
                  ] else
                    Text(t.noLessons),
                  const Divider(height: 32),
                  Wrap(
                    spacing: 10,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Icon(
                        Icons.local_fire_department_outlined,
                        color: theme.colorScheme.primary,
                      ),
                      Text(t.streak),
                      Text(
                        t.dayCount(report.streak),
                        style: theme.textTheme.titleMedium,
                      ),
                    ],
                  ),
                ],
              ),
            ),
          );
        }),
        if (place != null && currentTitle != null) ...[
          heading(t.continueStudy),
          Panel(
            child: ListTile(
              leading: const Icon(Icons.bookmark_outline),
              title: Text(currentTitle),
              trailing: const Icon(Icons.arrow_forward),
              onTap: () => context.go(
                studyPath(
                  chapter: place.chapter,
                  topic: place.topic,
                  lesson: place.lesson.pin,
                ),
              ),
            ),
          ),
        ] else if (dashboard.asData?.value.overall.total != 0 &&
            dashboard.hasValue) ...[
          gap,
          ActionButton(t.continueStudy, onPressed: () => context.go('/study')),
        ],
        heading(t.chapters),
        loadView(t, chapters, () => ref.invalidate(chapterList), (items) {
          if (items.isEmpty) return Text(t.studyEmpty);
          return loadView(
            t,
            counts,
            () => ref.invalidate(chapterCounts),
            (values) => Panel(
              child: Column(
                children: [
                  for (final item in items.take(3))
                    ListTile(
                      leading: const Icon(Icons.auto_stories_outlined),
                      title: Text(item.title),
                      subtitle: values.containsKey(item.pin.key)
                          ? Text(
                              t.lessonCount(
                                values[item.pin.key]!.completed,
                                values[item.pin.key]!.total,
                              ),
                            )
                          : null,
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => context.go(studyPath(chapter: item.pin.key)),
                    ),
                  TextButton(
                    onPressed: () => context.go('/study'),
                    child: Text(t.library),
                  ),
                ],
              ),
            ),
          );
        }),
        if (dashboard.asData?.value case final report?) ...[
          heading(t.recentStudy),
          if (report.days.isEmpty)
            Text(t.noActivity)
          else
            Panel(
              child: Column(
                children: [
                  for (final day in report.days)
                    ListTile(
                      leading: const Icon(Icons.calendar_today_outlined),
                      title: Text(
                        MaterialLocalizations.of(context)
                            .formatMediumDate(day.date),
                      ),
                      subtitle: Text(t.eventCount(day.events, day.lessons)),
                    ),
                ],
              ),
            ),
          heading(t.reviewAreas),
          if (report.weak.isEmpty)
            Text(t.nothingWeak)
          else
            _Review(report.weak, locale),
        ],
      ],
    );
  }
}

class _Review extends ConsumerWidget {
  const _Review(this.areas, this.locale);
  final List<WeakArea> areas;
  final String locale;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final provider = catalogueProvider((
      level: Level.concept,
      parent: null,
      locale: locale,
    ));
    return loadView(t, ref.watch(provider), () => ref.invalidate(provider), (
      items,
    ) {
      final titles = {for (final item in items) item.pin.key: item.title};
      final current = areas
          .where((area) => titles.containsKey(area.key))
          .take(3);
      if (current.isEmpty) return Text(t.nothingWeak);
      return Panel(
        child: Column(
          children: [
            for (final area in current)
              ListTile(
                title: Text(titles[area.key]!),
                subtitle: Text(area.mock ? t.mockLink : t.practiceLink),
                trailing: Text(_percent(area.accuracy, locale)),
              ),
          ],
        ),
      );
    });
  }
}
