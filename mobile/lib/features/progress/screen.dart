import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../design/answer_option.dart';
import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../learning/repository.dart';
import '../learning/state.dart';
import '../learning/study.dart';
import '../practice/run.dart';
import 'components.dart';
import 'repository.dart';

class ProgressScreen extends ConsumerWidget {
  const ProgressScreen({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final generation = ref.watch(generationProvider);
    return generation == null
        ? const SizedBox.shrink()
        : _Dashboard(key: ValueKey(generation));
  }
}

class _Dashboard extends ConsumerStatefulWidget {
  const _Dashboard({super.key});
  @override
  ConsumerState<_Dashboard> createState() => _DashboardState();
}

class _DashboardState extends ConsumerState<_Dashboard> {
  ViewKind view = ViewKind.overview;
  Window? dates;
  int offset = 0;
  final anchor = GlobalKey();
  late final AppLifecycleListener lifecycle;

  @override
  void initState() {
    super.initState();
    lifecycle = AppLifecycleListener(
      onResume: () {
        if (mounted) ref.invalidate(reportProvider);
      },
    );
  }

  @override
  void dispose() {
    lifecycle.dispose();
    super.dispose();
  }

  void page(int next, Window period) {
    if (next > 0) dates ??= period;
    setState(() => offset = next);
    final target = anchor.currentContext;
    if (target != null) Scrollable.ensureVisible(target);
  }

  Future<void> pickDates() async {
    final now = DateTime.now().toUtc();
    DateTime day(String iso) => DateTime.parse(iso);
    final selected = await showDateRangePicker(
      context: context,
      firstDate: DateTime(2000),
      builder: (context, child) => DatePickerTheme(
        data: DatePickerTheme.of(context).copyWith(
          rangePickerHeaderHeadlineStyle: Theme.of(context)
              .textTheme
              .titleSmall,
        ),
        child: child!,
      ),
      lastDate: DateTime(now.year, now.month, now.day),
      initialDateRange: dates == null
          ? null
          : DateTimeRange(start: day(dates!.start), end: day(dates!.end)),
    );
    if (selected == null || !mounted) return;
    DateTime utc(DateTime d) => DateTime.utc(d.year, d.month, d.day);
    if (utc(selected.end).difference(utc(selected.start)).inDays >= 366) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(Strings.of(context)!.rangeLimit)));
      return;
    }
    String iso(DateTime day) => day.toIso8601String().split('T').first;
    setState(() {
      dates = (start: iso(selected.start), end: iso(selected.end));
      offset = 0;
    });
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final locale = Localizations.localeOf(context).languageCode;
    final labels = {
      ViewKind.overview: t.overviewTab,
      ViewKind.chapters: t.chapters,
      ViewKind.topics: t.topics,
      ViewKind.concepts: t.conceptTab,
      ViewKind.weak: t.reviewAreas,
      ViewKind.trends: t.weeklyTab,
      ViewKind.activity: t.dailyTab,
      ViewKind.missed: t.missedTab,
    };
    final provider = reportProvider((
      view: view,
      dates: dates,
      offset: offset,
      locale: view == ViewKind.missed ? locale : '',
    ));
    void refresh() => ref.invalidate(provider);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          header: true,
          child: Text(
            t.progressTitle,
            style: Theme.of(context).textTheme.headlineLarge,
          ),
        ),
        Wrap(
          spacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            OutlinedButton.icon(
              onPressed: pickDates,
              icon: const Icon(Icons.date_range),
              label: Text(t.dateFilter),
            ),
            if (dates != null)
              TextButton(
                onPressed: () => setState(() {
                  dates = null;
                  offset = 0;
                }),
                child: Text(t.defaultRange),
              ),
            IconButton(
              tooltip: t.refreshData,
              onPressed: refresh,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 4,
          children: [
            for (final entry in labels.entries)
              ChoiceChip(
                label: Text(entry.value),
                selected: view == entry.key,
                onSelected: (_) => setState(() {
                  view = entry.key;
                  offset = 0;
                }),
              ),
          ],
        ),
        gap,
        SizedBox(key: anchor),
        loadView(t, ref.watch(provider), refresh, (report) {
          final missed = report is Missed;
          final previous = offset == 0
              ? null
              : () =>
                    page(offset - (missed ? 1 : reportPageSize), report.dates);
          final next = report.next == null
              ? null
              : () => page(report.next!, report.dates);
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Semantics(
                header: true,
                child: Text(
                  '${calendarDate(context, report.dates.start)} – ${calendarDate(context, report.dates.end)} UTC',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
              gap,
              switch (report) {
                Overview() => _Summary(report),
                Calendar() => ActivityChart(report, view == ViewKind.trends),
                Breakdown() => _Areas(report, view),
                Missed() => _Revision(report, key: ObjectKey(report)),
              },
              if (previous != null || next != null)
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  children: [
                    if (previous != null)
                      OutlinedButton(
                        onPressed: previous,
                        child: Text(missed ? t.examPrevious : t.priorPage),
                      ),
                    if (next != null)
                      FilledButton(
                        onPressed: next,
                        child: Text(missed ? t.nextPrompt : t.morePage),
                      ),
                  ],
                ),
            ],
          );
        }),
      ],
    );
  }
}

class _Summary extends StatelessWidget {
  const _Summary(this.data);
  final Overview data;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final exams = data.exams;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (data.lessonEvents == 0 &&
            data.results.practice.count == 0 &&
            data.results.mock.count == 0 &&
            exams.completed == 0) ...[
          Text(t.progressEmpty),
          gap,
        ],
        MetricPanel(t.studyTitle, Icons.menu_book_outlined, [
          LessonMeter(data.lessons),
          Text(t.rangeNote),
          OutlinedButton(
            onPressed: () => context.go('/study'),
            child: Text(t.study),
          ),
        ]),
        ReadinessCard(data.readiness),
        MetricPanel(t.practiceLink, Icons.school_outlined, [
          Accuracy(t.practiceStat, data.results.practice),
          OutlinedButton(
            onPressed: () => context.go('/test'),
            child: Text(t.practiceLink),
          ),
        ]),
        MetricPanel(t.mockLink, Icons.timer_outlined, [
          Accuracy(t.mockStat, data.results.mock),
          Text('${t.completedMocks} · ${exams.completed}'),
          if (exams.completed > 0) ...[
            Text('${t.passedStat} · ${exams.passed}'),
            Meter(t.passRate, exams.rate),
            Meter(t.meanScore, exams.average),
          ] else
            Text(t.noRecords),
          OutlinedButton(
            onPressed: () => context.go('/test?mode=mock'),
            child: Text(t.mockLink),
          ),
        ]),
        StreakCard(data),
      ],
    );
  }
}

class _Areas extends ConsumerWidget {
  const _Areas(this.data, this.view);
  final Breakdown data;
  final ViewKind view;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final level = switch (view) {
      ViewKind.chapters => Level.chapter,
      ViewKind.topics => Level.topic,
      _ => Level.concept,
    };
    if (data.areas.isEmpty) return Text(t.studyEmpty);
    final provider = catalogueProvider((
      level: level,
      parent: null,
      locale: Localizations.localeOf(context).languageCode,
    ));
    return loadView(t, ref.watch(provider), () => ref.invalidate(provider), (
      items,
    ) {
      final names = {for (final item in items) item.pin.key: item.title};
      Widget card(Area area) {
        final title = area.current ? names[area.key] : null;
        void practise() {
          final generation = ref.read(generationProvider);
          if (generation == null) return;
          final run = ref.read(runProvider);
          if (run.stage == Stage.summary || run.stage == Stage.ended) {
            run.reset();
          }
          context.go(
            '/test',
            extra: (generation: generation, level: level, key: area.key),
          );
        }

        return MetricPanel(title ?? t.pastArea, Icons.layers_outlined, [
          if (area.lessons case final Count count) LessonMeter(count),
          if (area.practice case final Performance p)
            Accuracy(t.practiceStat, p),
          if (area.mock case final Performance m) Accuracy(t.mockStat, m),
          if (title != null)
            OutlinedButton(onPressed: practise, child: Text(t.focusPractice)),
        ]);
      }

      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(view == ViewKind.weak ? t.weakNote : t.areaNote),
          gap,
          for (final area in data.areas) card(area),
        ],
      );
    });
  }
}

class _Revision extends StatefulWidget {
  const _Revision(this.data, {super.key});
  final Missed data;
  @override
  State<_Revision> createState() => _RevisionState();
}

class _RevisionState extends State<_Revision> {
  int? selection;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final item = widget.data.questions.firstOrNull;
    return MetricPanel(t.missedTab, Icons.replay, [
      if (item == null)
        Text(t.missedEmpty)
      else ...[
        Text(t.recallNote),
        Text(item.prompt, style: Theme.of(context).textTheme.titleMedium),
        for (final (index, label) in item.labels.indexed)
          AnswerOption(
            label,
            selected: selection == index,
            onTap: () => setState(() => selection = index),
          ),
      ],
      ActionButton(t.practiceLink, onPressed: () => context.go('/test')),
    ]);
  }
}
