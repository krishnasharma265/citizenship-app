import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../design/answer_option.dart';
import '../../design/components.dart';
import '../../design/landscape.dart';
import '../../l10n/strings.dart';
import '../learning/study.dart';
import 'controller.dart';
import 'repository.dart';

String _time(int seconds) =>
    '${(seconds ~/ 60).toString().padLeft(2, '0')}:${(seconds % 60).toString().padLeft(2, '0')}';
String _percent(BuildContext context, num n) => (NumberFormat.percentPattern(
  Localizations.localeOf(context).languageCode,
)..maximumFractionDigits = 2).format(n / 100);
String _language(Strings t, String code) => code == 'fr' ? t.french : t.english;

class ExamScreen extends ConsumerStatefulWidget {
  const ExamScreen({super.key});
  @override
  ConsumerState<ExamScreen> createState() => _ScreenState();
}

class _ScreenState extends ConsumerState<ExamScreen> {
  late final AppLifecycleListener lifecycle;
  void refresh() {
    if (mounted) ref.read(examProvider).foreground();
  }

  @override
  void initState() {
    super.initState();
    lifecycle = AppLifecycleListener(onResume: refresh);
    WidgetsBinding.instance.addPostFrameCallback((_) => refresh());
  }

  @override
  void dispose() {
    lifecycle.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final exam = ref.watch(examProvider);
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    return ListenableBuilder(
      listenable: exam,
      builder: (context, _) {
        final a = exam.attempt;
        final error = exam.error;
        final active = exam.active;
        return Scaffold(
          body: SafeArea(
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 700),
                child: Column(
                  children: [
                    Padding(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 4,
                      ),
                      child: Row(
                        children: [
                          IconButton(
                            tooltip: active ? t.examExit : t.backHome,
                            icon: Icon(active ? Icons.close : Icons.arrow_back),
                            onPressed: () => context.go('/'),
                          ),
                          if (active) ...[
                            Expanded(
                              child: Text(
                                _language(t, a!.locale),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                            _TimerBar(exam),
                          ] else ...[
                            const TrailMark(size: 32),
                            const Spacer(),
                            TextButton(
                              onPressed: () => ref
                                  .read(localeProvider.notifier)
                                  .toggle(Localizations.localeOf(context)),
                              child: Text(
                                t.languageCode,
                                semanticsLabel: t.language,
                              ),
                            ),
                            IconButton(
                              tooltip: theme.brightness == Brightness.dark
                                  ? t.light
                                  : t.dark,
                              icon: const Icon(Icons.brightness_6_outlined),
                              onPressed: () => ref
                                  .read(themeProvider.notifier)
                                  .toggle(theme.brightness),
                            ),
                          ],
                        ],
                      ),
                    ),
                    if (active && !exam.expired && a!.questions.isNotEmpty)
                      LinearProgressIndicator(
                        value: exam.answered / a.questions.length,
                        semanticsLabel: t.answeredLabel(
                          exam.answered,
                          a.questions.length,
                        ),
                        minHeight: 5,
                      ),
                    Expanded(
                      child: ListView(
                        key: ValueKey((
                          exam.page,
                          exam.index,
                          exam.expired,
                          exam.needsSync,
                          exam.offset,
                          error != null,
                        )),
                        padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
                        children: [
                          if (error != null) ...[
                            ErrorState(
                              error == Failure.unavailable && exam.creating
                                  ? t.examUnavailable
                                  : failureText(t, error),
                            ),
                            if (exam.pendingChoice != null)
                              Text(t.examUnsynced)
                            else if (active)
                              Text(t.examWaiting),
                            if (!exam.busy)
                              OutlinedButton(
                                onPressed: exam.retry,
                                child: Text(
                                  active && !exam.expired
                                      ? t.examSync
                                      : t.retry,
                                ),
                              ),
                            gap,
                          ],
                          if (exam.busy) ...[
                            Center(child: LoadingState(t.start)),
                            gap,
                          ],
                          if (exam.expired) ...[
                            _Heading(t.examExpired),
                          ] else if (active && a!.unavailable) ...[
                            _Heading(t.examUnavailableQuestion),
                            gap,
                            ActionButton(
                              t.examSettle,
                              onPressed: exam.busy || exam.needsSync
                                  ? null
                                  : () => exam.finish(),
                            ),
                          ] else if (exam.needsSync &&
                              !active &&
                              !exam.busy) ...[
                            TextButton(
                              onPressed: () => exam.home(),
                              child: Text(t.examReturn),
                            ),
                          ] else if (!exam.needsSync) ...[
                            if (exam.notice != null && active) ...[
                              _Notice(switch (exam.notice!) {
                                ExamNotice.changed => t.examChanged,
                                ExamNotice.notSaved => t.examNotSaved,
                                ExamNotice.savedRecovered => t.examSaved,
                              }),
                              gap,
                            ],
                            switch (exam.page) {
                              ExamPage.home => _Home(exam),
                              ExamPage.instructions => _Instructions(exam),
                              ExamPage.question => _Question(exam),
                              ExamPage.review => _Review(exam),
                              ExamPage.confirm => _Confirm(exam),
                              ExamPage.results => _Results(exam),
                            },
                          ],
                          if (!active) ...[
                            gap,
                            Text(
                              t.disclaimer,
                              textAlign: TextAlign.center,
                              style: theme.textTheme.bodySmall,
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

class _Heading extends StatelessWidget {
  const _Heading(this.text);
  final String text;
  @override
  Widget build(BuildContext context) => Semantics(
    header: true,
    child: Text(text, style: Theme.of(context).textTheme.headlineLarge),
  );
}

class _Notice extends StatelessWidget {
  const _Notice(this.text);
  final String text;
  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Panel(
      child: Padding(padding: const EdgeInsets.all(16), child: Text(text)),
    ),
  );
}

class _TimerBar extends StatelessWidget {
  const _TimerBar(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final a = exam.attempt!;
    final time = _time(exam.seconds);
    final low =
        exam.remaining * 10 <= a.deadline.difference(a.started).inMilliseconds;
    final color = low ? theme.colorScheme.error : theme.colorScheme.primary;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: low
            ? theme.colorScheme.errorContainer
            : theme.colorScheme.primaryContainer,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Semantics(
              liveRegion: low,
              label: low ? t.examWarning : null,
              child: Icon(
                low ? Icons.warning_amber_rounded : Icons.timer_outlined,
                color: color,
              ),
            ),
            const SizedBox(width: 8),
            Text(
              time,
              semanticsLabel: t.examRemaining(time),
              style: theme.textTheme.titleMedium!.copyWith(
                color: color,
                fontFeatures: const [FontFeature.tabularFigures()],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Home extends StatelessWidget {
  const _Home(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final home = exam.overview;
    if (home == null) return const SizedBox.shrink();
    final theme = Theme.of(context);
    final t = Strings.of(context)!;
    final rules = home.rules;
    final lang = Localizations.localeOf(context).languageCode;
    final running = home.entries.any((e) => e.status == ExamStatus.running);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Heading(t.mockLink),
        gap,
        if (exam.offset == 0) ...[
          Panel(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Align(
                    alignment: AlignmentDirectional.centerStart,
                    child: Icon(
                      Icons.timer_outlined,
                      color: theme.colorScheme.primary,
                      size: 36,
                    ),
                  ),
                  gap,
                  Text(t.examIntro, style: theme.textTheme.bodyLarge),
                  gap,
                  if (rules == null)
                    Text(t.examUnavailable)
                  else ...[
                    Text(
                      t.examDetails(rules.count, _time(rules.seconds)),
                      style: theme.textTheme.titleLarge,
                    ),
                    gap,
                    if (!running)
                      ActionButton(
                        t.examInstructions,
                        onPressed: exam.busy
                            ? null
                            : () => exam.instructions(
                                rules.languages.contains(lang)
                                    ? lang
                                    : rules.languages.first,
                              ),
                      ),
                  ],
                ],
              ),
            ),
          ),
          gap,
        ],
        Semantics(
          header: true,
          child: Text(t.examHistory, style: theme.textTheme.titleLarge),
        ),
        gap,
        if (home.entries.isEmpty) Text(t.examEmpty),
        for (final entry in home.entries) ...[
          Panel(
            child: ListTile(
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 16,
                vertical: 10,
              ),
              title: Text(switch (entry.status) {
                ExamStatus.running => t.examResume,
                ExamStatus.invalidated => t.examInvalid,
                ExamStatus.completed =>
                  '${entry.passed == true ? t.examPass : t.examFail} · ${_percent(context, entry.percent!)}',
              }, style: theme.textTheme.titleMedium),
              subtitle: Text(
                '${MaterialLocalizations.of(context).formatMediumDate(entry.started)} · ${MaterialLocalizations.of(context).formatTimeOfDay(TimeOfDay.fromDateTime(entry.started))} · ${entry.locale.toUpperCase()}',
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: exam.busy ? null : () => exam.open(entry.id),
            ),
          ),
          gap,
        ],
        if (home.next != null)
          TextButton(
            onPressed: () => exam.home(home.next!),
            child: Text(t.earlierPractice),
          ),
        if (exam.offset > 0)
          TextButton(
            onPressed: () => exam.home(exam.offset - 20),
            child: Text(t.laterPractice),
          ),
      ],
    );
  }
}

class _Instructions extends StatelessWidget {
  const _Instructions(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final rules = exam.overview!.rules!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Heading(t.examInstructions),
        gap,
        _Notice(
          [
            t.examDetails(rules.count, _time(rules.seconds)),
            t.examTarget(rules.threshold),
            rules.formats
                .map((v) => v == 'true_false' ? t.trueFalse : t.examChoice)
                .join(' · '),
          ].join('\n'),
        ),
        gap,
        Text(t.examRules, style: Theme.of(context).textTheme.bodyLarge),
        gap,
        Text(t.examFlagsHint),
        gap,
        Text(t.examLanguage, style: Theme.of(context).textTheme.titleMedium),
        Wrap(
          spacing: 8,
          children: [
            for (final code in rules.languages)
              ChoiceChip(
                label: Text(_language(t, code)),
                selected: exam.locale == code,
                onSelected: exam.busy || exam.creating
                    ? null
                    : (_) => exam.selectLanguage(code),
              ),
          ],
        ),
        gap,
        if (!exam.creating)
          ActionButton(t.examStart, onPressed: exam.busy ? null : exam.start),
        TextButton(
          onPressed: exam.busy ? null : () => exam.home(),
          child: Text(t.examReturn),
        ),
      ],
    );
  }
}

class _Question extends StatelessWidget {
  const _Question(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final questions = exam.attempt!.questions;
    final i = exam.index;
    final q = questions[i];
    final flag = exam.marked.contains(i);
    final enabled = exam.editable;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          t.practicePosition(q.position, questions.length),
          style: theme.textTheme.labelLarge!.copyWith(
            color: theme.colorScheme.primary,
          ),
        ),
        const SizedBox(height: 8),
        Semantics(
          header: true,
          liveRegion: true,
          child: Text(
            q.prompt,
            style: theme.textTheme.titleLarge!.copyWith(height: 1.4),
          ),
        ),
        gap,
        Text(q.format == 'true_false' ? t.trueFalse : t.chooseOne),
        gap,
        for (final choice in q.options) ...[
          AnswerOption(
            choice.label,
            selected: (exam.pendingChoice ?? q.saved) == choice.id,
            onTap: enabled ? () => exam.choose(choice.id) : null,
          ),
          const SizedBox(height: 12),
        ],
        Semantics(
          liveRegion: true,
          child: Text(
            exam.pendingChoice != null
                ? t.examSaving
                : q.saved != null
                ? t.examSaved
                : t.examPick,
            style: theme.textTheme.labelLarge,
          ),
        ),
        TextButton.icon(
          onPressed: enabled ? exam.flag : null,
          icon: Icon(flag ? Icons.flag : Icons.outlined_flag),
          label: Text(flag ? t.examUnmark : t.examMark),
        ),
        gap,
        if (i + 1 < questions.length)
          ActionButton(
            t.nextPrompt,
            onPressed: enabled ? () => exam.go(ExamPage.question, i + 1) : null,
          ),
        if (i > 0)
          OutlinedButton(
            onPressed: enabled ? () => exam.go(ExamPage.question, i - 1) : null,
            child: Text(t.examPrevious),
          ),
        TextButton(
          onPressed: enabled ? () => exam.go(ExamPage.review) : null,
          child: Text(t.examReview),
        ),
      ],
    );
  }
}

class _Review extends StatelessWidget {
  const _Review(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final questions = exam.attempt!.questions;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Heading(t.examReview),
        gap,
        Text(t.answeredLabel(exam.answered, questions.length)),
        gap,
        for (final (i, q) in questions.indexed) ...[
          Panel(
            child: ListTile(
              leading: Icon(
                q.saved == null
                    ? Icons.radio_button_unchecked
                    : Icons.check_circle_outline,
              ),
              title: Text(t.practicePosition(q.position, questions.length)),
              subtitle: Text(
                [
                  q.saved == null ? t.examBlank : t.examAnswered,
                  if (exam.marked.contains(i)) t.examFlagged,
                ].join(' · '),
              ),
              trailing: Icon(
                exam.marked.contains(i) ? Icons.flag : Icons.chevron_right,
              ),
              onTap: exam.editable ? () => exam.go(ExamPage.question, i) : null,
            ),
          ),
          const SizedBox(height: 8),
        ],
        gap,
        ActionButton(
          t.examSubmit,
          onPressed: exam.editable ? () => exam.go(ExamPage.confirm) : null,
        ),
      ],
    );
  }
}

class _Confirm extends StatelessWidget {
  const _Confirm(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final total = exam.attempt!.questions.length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Heading(t.examConfirm),
        gap,
        _Notice(
          '${t.answeredLabel(exam.answered, total)}\n${t.examBlank} · ${total - exam.answered}\n${t.examFlagged} · ${exam.marked.length}',
        ),
        gap,
        Text(t.examFinal),
        gap,
        ActionButton(
          t.examSubmit,
          onPressed: exam.editable ? () => exam.finish() : null,
        ),
        TextButton(
          onPressed: exam.editable ? () => exam.go(ExamPage.review) : null,
          child: Text(t.examCancel),
        ),
      ],
    );
  }
}

class _Results extends StatelessWidget {
  const _Results(this.exam);
  final ExamController exam;
  @override
  Widget build(BuildContext context) {
    final a = exam.attempt!;
    final result = a.result;
    final theme = Theme.of(context);
    final t = Strings.of(context)!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (result == null) ...[
          _Heading(t.examInvalid),
          gap,
          Text(t.examInvalidHint),
        ] else ...[
          _Heading(t.examResult),
          gap,
          Panel(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    result.passed ? t.examPass : t.examFail,
                    style: theme.textTheme.titleLarge,
                  ),
                  gap,
                  Wrap(
                    spacing: 20,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Text(
                        '${result.score} / ${result.total}',
                        style: theme.textTheme.headlineLarge,
                      ),
                      Text(
                        _percent(context, result.percent),
                        style: theme.textTheme.titleLarge,
                      ),
                    ],
                  ),
                  gap,
                  LinearProgressIndicator(
                    value: result.percent / 100,
                    semanticsLabel: t.examResult,
                    minHeight: 10,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  gap,
                  Text(
                    '${t.wrong} · ${result.incorrect}\n${t.examBlank} · ${result.unanswered}',
                  ),
                  const Divider(height: 28),
                  Text(result.timedOut ? t.examTimeout : t.examManual),
                  Text(t.examTaken(_time(result.seconds))),
                ],
              ),
            ),
          ),
          gap,
          if (a.review.isEmpty)
            Text(t.examNoReview)
          else
            for (final row in a.review) ...[
              Panel(
                child: ExpansionTile(
                  title: Text(
                    t.practicePosition(row.question.position, result.total),
                  ),
                  subtitle: Text(
                    row.question.saved == null
                        ? t.examBlank
                        : row.correct
                        ? t.right
                        : t.wrong,
                  ),
                  leading: Icon(
                    row.correct
                        ? Icons.check_circle_outline
                        : Icons.cancel_outlined,
                    color: row.correct
                        ? theme.colorScheme.primary
                        : theme.colorScheme.error,
                  ),
                  childrenPadding: const EdgeInsets.all(16),
                  expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      row.question.prompt,
                      style: theme.textTheme.titleMedium,
                    ),
                    gap,
                    Text(t.chosenLabel, style: theme.textTheme.labelLarge),
                    Text(
                      row.question.options
                              .where((o) => o.id == row.question.saved)
                              .firstOrNull
                              ?.label ??
                          t.examBlank,
                    ),
                    gap,
                    Text(t.examAnswerKey, style: theme.textTheme.labelLarge),
                    Text(row.answer),
                    gap,
                    Text(t.why, style: theme.textTheme.labelLarge),
                    Text(row.explanation),
                    gap,
                    Text(t.sources, style: theme.textTheme.labelLarge),
                    for (final source in row.sources) ...[
                      Text(source.title),
                      Text('${source.authority} · ${source.locator}'),
                      SelectableText(source.url),
                      gap,
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 8),
            ],
        ],
        gap,
        ActionButton(t.examReturn, onPressed: () => exam.home()),
      ],
    );
  }
}
