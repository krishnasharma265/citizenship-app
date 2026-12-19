import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../learning/repository.dart';
import '../learning/study.dart';
import 'repository.dart';

String percent(BuildContext context, num? value) => value == null
    ? '—'
    : (NumberFormat.percentPattern(
        Localizations.localeOf(context).languageCode,
      )..maximumFractionDigits = 2).format(value / 100);
String calendarDate(BuildContext context, String iso) =>
    DateFormat.yMMMd(Localizations.localeOf(context).languageCode)
        .format(DateTime.parse(iso));

class MetricPanel extends StatelessWidget {
  const MetricPanel(this.title, this.icon, this.children, {super.key});
  final String title;
  final IconData icon;
  final List<Widget> children;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Panel(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(icon, color: theme.colorScheme.primary),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Semantics(
                      header: true,
                      child: Text(title, style: theme.textTheme.titleLarge),
                    ),
                  ),
                ],
              ),
              for (final child in children) ...[
                const SizedBox(height: 12),
                child,
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class Meter extends StatelessWidget {
  const Meter(this.label, this.value, {super.key});
  final String label;
  final num? value;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final text = percent(context, value);
    return Semantics(
      label: label,
      value: value == null ? null : text,
      excludeSemantics: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            children: [
              Text(label, style: theme.textTheme.titleSmall),
              if (value != null)
                Text(
                  text,
                  style: theme.textTheme.titleLarge?.copyWith(
                    color: theme.colorScheme.primary,
                  ),
                ),
            ],
          ),
          if (value != null) ...[
            const SizedBox(height: 8),
            LinearProgressIndicator(
              value: value! / 100,
              minHeight: 9,
              borderRadius: BorderRadius.circular(8),
            ),
          ],
        ],
      ),
    );
  }
}

class LessonMeter extends StatelessWidget {
  const LessonMeter(this.count, {super.key});
  final Count count;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    return Meter(
      count.total == 0
          ? t.noLessons
          : t.lessonCount(count.completed, count.total),
      count.percent,
    );
  }
}

class Accuracy extends StatelessWidget {
  const Accuracy(this.label, this.score, {super.key, this.compact = false});
  final Performance score;
  final String label;
  final bool compact;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final status = switch (score.classification) {
      'low_observed_accuracy' => t.lowObserved,
      'consistently_strong' => t.steadyObserved,
      'improving' => t.gainObserved,
      'mixed' => t.mixedObserved,
      _ => t.notEnough,
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Meter(label, score.accuracy),
        const SizedBox(height: 6),
        Text(
          score.count == 0
              ? t.noSample
              : [
                  t.accuracyDetail(score.correct, score.count),
                  if (!compact) status,
                ].join(' · '),
        ),
      ],
    );
  }
}

class ReadinessCard extends StatelessWidget {
  const ReadinessCard(this.data, {super.key});
  final Readiness data;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final status = switch (data.status) {
      'meets_study_targets' => t.readyMet,
      'needs_practice' => t.readyMore,
      _ => t.notEnough,
    };
    final reasons = {
      'need_20_practice_answers': t.needPractice,
      'need_3_completed_mocks': t.needMocks,
      'no_current_topics': t.needTopics,
      'practice_below_target': t.belowPractice,
      'fewer_than_two_recent_passes': t.belowMocks,
      'topic_coverage_below_target': t.belowCoverage,
    };
    final scheme = Theme.of(context).colorScheme;
    return MetricPanel(t.readinessTitle, Icons.explore_outlined, [
      Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: scheme.primaryContainer,
          borderRadius: BorderRadius.circular(16),
        ),
        child: Text(
          status,
          style: Theme.of(context).textTheme.titleMedium
              ?.copyWith(color: scheme.onPrimaryContainer),
        ),
      ),
      for (final reason in data.reasons)
        if (reasons[reason] case final String message) Text('• $message'),
      Text(
        '${t.practiceVolume} · ${data.count}\n${percent(context, data.accuracy)} · ${t.targetStat} ${percent(context, data.practiceTarget)}',
      ),
      Text(
        '${t.mockPasses} · ${data.passes}/${data.mocks} · ${t.targetStat} ${data.requiredPasses}',
      ),
      Text(
        '${t.topicCoverage} · ${data.covered}/${data.total}\n${percent(context, data.coverage)} · ${t.targetStat} ${percent(context, data.coverageTarget)}',
      ),
      const Divider(),
      Text(t.readyNote),
    ]);
  }
}

class StreakCard extends StatelessWidget {
  const StreakCard(this.data, {super.key});
  final Overview data;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    return MetricPanel(t.streak, Icons.local_fire_department_outlined, [
      Text(
        t.dayCount(data.current),
        style: Theme.of(context).textTheme.headlineMedium,
      ),
      Text('${t.longestStat} · ${t.dayCount(data.longest)}'),
      Text('${t.activeStat} · ${data.active}'),
    ]);
  }
}

class ActivityChart extends StatelessWidget {
  const ActivityChart(this.data, this.weekly, {super.key});
  final Calendar data;
  final bool weekly;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (weekly) ...[Text(t.weeklyNote), gap],
        if (data.buckets.isEmpty) Text(t.progressEmpty),
        for (final bucket in data.buckets)
          MetricPanel(
            calendarDate(context, bucket.date),
            weekly ? Icons.timeline : Icons.today,
            [
              Text(t.eventCount(bucket.events, bucket.lessons)),
              Accuracy(t.practiceStat, bucket.results.practice, compact: true),
              Accuracy(t.mockStat, bucket.results.mock, compact: true),
            ],
          ),
      ],
    );
  }
}
