import 'package:go_router/go_router.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../learning/repository.dart';
import '../learning/state.dart';
import '../learning/study.dart';
import 'repository.dart';
import 'run.dart';

typedef PracticeFocus = ({int generation, Level level, String key});

enum _Scope { all, chapter, topic }

class PracticeSetup extends ConsumerStatefulWidget {
  const PracticeSetup(this.run, {super.key});
  final PracticeRun run;
  @override
  ConsumerState<PracticeSetup> createState() => _SetupState();
}

class _SetupState extends ConsumerState<PracticeSetup> {
  _Scope scope = _Scope.all;
  String? chapter, topic;
  Difficulty? difficulty;
  final count = TextEditingController(text: '5');
  bool invalid = false, history = false;
  int offset = 0;

  @override
  void dispose() {
    count.dispose();
    super.dispose();
  }

  Widget _options<T>(
    String title,
    Map<T, String> labels,
    T selected,
    ValueChanged<T> change,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(title, style: Theme.of(context).textTheme.titleMedium),
        ),
        const SizedBox(height: 6),
        Wrap(
          spacing: 8,
          runSpacing: 4,
          children: [
            for (final entry in labels.entries)
              ChoiceChip(
                label: Text(entry.value),
                selected: selected == entry.key,
                onSelected: widget.run.busy
                    ? null
                    : (_) => setState(() => change(entry.key)),
              ),
          ],
        ),
        gap,
      ],
    );
  }

  Widget _history(Strings t) {
    final provider = practiceHistoryProvider(offset);
    return loadView(t, ref.watch(provider), () => ref.invalidate(provider), (
      sessions,
    ) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (sessions.isEmpty) Text(t.noPractice),
          for (final past in sessions) ...[
            Panel(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      '${MaterialLocalizations.of(context).formatMediumDate(past.started)} · ${MaterialLocalizations.of(context).formatTimeOfDay(TimeOfDay.fromDateTime(past.started))} · ${past.locale.toUpperCase()}',
                      style: Theme.of(context).textTheme.labelLarge,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      past.completed ? t.practiceDone : t.practiceOpen,
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    Text(t.answeredLabel(past.results.length, past.length)),
                    Text(
                      t.resultLabel(
                        past.results.length,
                        past.results.values.where((v) => v).length,
                      ),
                    ),
                    if (past.results.isNotEmpty)
                      ExpansionTile(
                        title: Text(t.historyDetail),
                        tilePadding: EdgeInsets.zero,
                        children: [
                          for (final (index, correct)
                              in past.results.values.indexed)
                            ListTile(
                              contentPadding: EdgeInsets.zero,
                              leading: Icon(
                                correct
                                    ? Icons.check_circle
                                    : Icons.cancel_outlined,
                                color: correct
                                    ? Theme.of(context).colorScheme.primary
                                    : Theme.of(context).colorScheme.error,
                              ),
                              title: Text(
                                t.practicePosition(index + 1, past.length),
                              ),
                              subtitle: Text(correct ? t.right : t.wrong),
                            ),
                        ],
                      ),
                    if (!past.completed)
                      OutlinedButton(
                        onPressed: widget.run.busy
                            ? null
                            : () => widget.run.resume(past),
                        child: Text(t.resumePractice),
                      ),
                  ],
                ),
              ),
            ),
            gap,
          ],
          if (offset > 0)
            TextButton(
              onPressed: () => setState(() => offset -= 20),
              child: Text(t.laterPractice),
            ),
          if (sessions.length == 20 && offset < 1000000)
            TextButton(
              onPressed: () => setState(() => offset += 20),
              child: Text(t.earlierPractice),
            ),
        ],
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final locale = Localizations.localeOf(context).languageCode;
    final run = widget.run;
    final error = run.failure;
    final extra = GoRouterState.of(context).extra;
    final focus =
        extra is PracticeFocus &&
            extra.generation == ref.watch(generationProvider)
        ? extra
        : null;
    final targets = focus == null || history
        ? null
        : catalogueProvider((level: focus.level, parent: null, locale: locale));
    final targetData = targets == null ? null : ref.watch(targets);
    final target = targetData?.asData?.value
        .where((s) => s.pin.key == focus?.key)
        .firstOrNull;
    final chapters = scope == _Scope.all || history
        ? null
        : catalogueProvider((
            level: Level.chapter,
            parent: null,
            locale: locale,
          ));
    final chaptersData = chapters == null ? null : ref.watch(chapters);
    final chapterValid =
        chaptersData?.asData?.value.any((c) => c.pin.key == chapter) ?? false;
    final topics = scope == _Scope.topic && chapterValid
        ? catalogueProvider((
            level: Level.topic,
            parent: chapter,
            locale: locale,
          ))
        : null;
    final topicsData = topics == null ? null : ref.watch(topics);
    final topicValid =
        topicsData?.asData?.value.any((c) => c.pin.key == topic) ?? false;
    final ready = focus != null
        ? target != null
        : scope == _Scope.all ||
              chapterValid && (scope != _Scope.topic || topicValid);
    Widget units(List<Section> items, bool parent) {
      if (items.isEmpty) {
        return Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: Text(t.studyEmpty),
        );
      }
      return _options<String?>(
        parent ? t.chapters : t.topics,
        {for (final item in items) item.pin.key: item.title},
        parent ? chapter : topic,
        (key) {
          if (parent) {
            chapter = key;
            topic = null;
          } else {
            topic = key;
          }
        },
      );
    }

    void start() {
      final length = int.tryParse(count.text.trim());
      if (length == null || length < 1 || length > 50) {
        setState(() => invalid = true);
        return;
      }
      FocusScope.of(context).unfocus();
      run.start((
        locale: locale,
        length: length,
        chapter: focus?.level == Level.chapter
            ? focus?.key
            : scope == _Scope.all
            ? null
            : chapter,
        topic: focus?.level == Level.topic
            ? focus?.key
            : scope == _Scope.topic
            ? topic
            : null,
        concept: focus?.level == Level.concept ? focus?.key : null,
        difficulty: difficulty,
      ));
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          header: true,
          child: Text(
            history ? t.pastPractice : t.practiceTitle,
            style: Theme.of(context).textTheme.headlineLarge,
          ),
        ),
        if (run.member && !history)
          OutlinedButton.icon(
            onPressed: run.busy ? null : () => context.go('/test?mode=mock'),
            icon: const Icon(Icons.timer_outlined),
            label: Text(t.mockLink),
          ),
        if (run.member)
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              icon: Icon(history ? Icons.arrow_back : Icons.history),
              onPressed: run.busy
                  ? null
                  : () {
                      setState(() {
                        history = !history;
                        offset = 0;
                      });
                      run.reset();
                    },
              label: Text(history ? t.newPractice : t.pastPractice),
            ),
          )
        else ...[
          gap,
          if (ref.read(sessionProvider).failure == Failure.unauthorized)
            ErrorState(t.expired),
          Text(t.guestPolicy),
        ],
        gap,
        if (!history) ...[
          Panel(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (targets != null) ...[
                    loadView(
                      t,
                      targetData!,
                      () => ref.invalidate(targets),
                      (_) => Text(
                        target?.title ?? t.studyEmpty,
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                    ),
                    TextButton(
                      onPressed: run.busy ? null : () => context.go('/test'),
                      child: Text(t.clearFocus),
                    ),
                    gap,
                  ] else
                    _options(
                      t.chooseScope,
                      {
                        _Scope.all: t.allScope,
                        _Scope.chapter: t.chapterScope,
                        _Scope.topic: t.topicScope,
                      },
                      scope,
                      (value) {
                        scope = value;
                        chapter = null;
                        topic = null;
                      },
                    ),
                  if (chapters != null)
                    loadView(
                      t,
                      chaptersData!,
                      () => ref.invalidate(chapters),
                      (items) => units(items, true),
                    ),
                  if (topics != null)
                    loadView(
                      t,
                      topicsData!,
                      () => ref.invalidate(topics),
                      (items) => units(items, false),
                    ),
                  _options<Difficulty?>(
                    t.difficulty,
                    {
                      null: t.anyDifficulty,
                      Difficulty.introductory: t.introductory,
                      Difficulty.intermediate: t.intermediate,
                      Difficulty.advanced: t.advanced,
                    },
                    difficulty,
                    (value) => difficulty = value,
                  ),
                  TextField(
                    controller: count,
                    enabled: !run.busy,
                    keyboardType: TextInputType.number,
                    onChanged: (_) {
                      if (invalid) setState(() => invalid = false);
                    },
                    decoration: InputDecoration(
                      labelText: t.howMany,
                      helperText: t.rangeHint,
                      helperMaxLines: 5,
                      errorMaxLines: 5,
                      errorText: invalid ? t.rangeHint : null,
                    ),
                  ),
                  gap,
                  Text(t.practiceLanguage),
                ],
              ),
            ),
          ),
          gap,
        ],
        if (error != null) ...[
          ErrorState(
            error == Failure.conflict ? t.noQuestions : failureText(t, error),
          ),
          if (!history &&
              {
                Failure.offline,
                Failure.timeout,
                Failure.unavailable,
                Failure.unexpected,
              }.contains(error))
            Text(t.creationUnknown),
          gap,
        ],
        if (run.busy)
          Center(child: LoadingState(t.start))
        else if (!history)
          ActionButton(t.startPractice, onPressed: ready ? start : null),
        if (history) _history(t),
      ],
    );
  }
}
