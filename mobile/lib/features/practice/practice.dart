import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../design/answer_option.dart';
import '../../l10n/strings.dart';
import '../learning/study.dart';
import 'repository.dart';
import 'run.dart';
import 'setup.dart';

class PracticePage extends ConsumerStatefulWidget {
  const PracticePage({super.key});
  @override
  ConsumerState<PracticePage> createState() => _PracticePageState();
}

class _PracticePageState extends ConsumerState<PracticePage> {
  late final AppLifecycleListener lifecycle;

  @override
  void initState() {
    super.initState();
    lifecycle = AppLifecycleListener(onResume: _refresh);
    final run = ref.read(runProvider);
    if (run.stage == Stage.question) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted && identical(run, ref.read(runProvider))) _refresh();
      });
    }
  }

  void _refresh() {
    ref.read(runProvider).revalidate();
  }

  @override
  void dispose() {
    lifecycle.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final run = ref.watch(runProvider);
    return ListenableBuilder(
      listenable: run,
      builder: (context, _) {
        final t = Strings.of(context)!;
        final theme = Theme.of(context);
        final stage = run.stage;
        if (stage == Stage.setup) {
          return PracticeSetup(run, key: ObjectKey(run));
        }
        if (stage == Stage.ended) {
          return ErrorState(switch (run.failure) {
            Failure.withdrawn => t.questionGone,
            Failure.conflict => t.turnChanged,
            _ => t.practiceGone,
          }, action: ActionButton(t.newPractice, onPressed: run.reset));
        }
        final turn = run.turn!;
        if (stage == Stage.summary) {
          return Panel(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Icon(
                    Icons.task_alt_rounded,
                    size: 64,
                    color: theme.colorScheme.primary,
                  ),
                  gap,
                  Semantics(
                    header: true,
                    liveRegion: true,
                    child: Text(
                      t.finishedPractice,
                      style: theme.textTheme.headlineLarge,
                    ),
                  ),
                  gap,
                  Text(
                    t.resultLabel(run.graded, run.correct),
                    style: theme.textTheme.titleLarge,
                  ),
                  if (run.graded != turn.length) Text(t.partialResults),
                  gap,
                  ActionButton(t.newPractice, onPressed: run.reset),
                ],
              ),
            ),
          );
        }
        return _Question(
          run,
          key: ValueKey((turn.session, turn.prompt!.id, stage)),
        );
      },
    );
  }
}

class _Question extends StatefulWidget {
  const _Question(this.run, {super.key});
  final PracticeRun run;
  @override
  State<_Question> createState() => _QuestionState();
}

class _QuestionState extends State<_Question> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) Scrollable.ensureVisible(context, alignment: 0);
    });
  }

  Future<void> _leave(Strings t) async {
    final leave = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: Text(t.leavePractice),
        content: Text(widget.run.member ? t.leaveMember : t.leaveGuest),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: Text(t.keepGoing),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: Text(t.leavePractice),
          ),
        ],
      ),
    );
    if (mounted && leave == true) widget.run.reset();
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final run = widget.run;
    final turn = run.turn!;
    final prompt = turn.prompt!;
    final grade = run.feedback;
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final position = t.practicePosition(prompt.position, turn.length);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(position, style: theme.textTheme.titleMedium),
            Text(
              turn.locale == 'fr' ? t.french : t.english,
              style: theme.textTheme.labelLarge,
            ),
          ],
        ),
        gap,
        LinearProgressIndicator(
          value: prompt.position / turn.length,
          semanticsLabel: position,
          minHeight: 8,
          borderRadius: BorderRadius.circular(12),
        ),
        gap,
        Text(
          prompt.kind == QuestionKind.trueFalse ? t.trueFalse : t.chooseOne,
          style: theme.textTheme.labelLarge!.copyWith(color: colors.primary),
        ),
        const SizedBox(height: 8),
        Semantics(
          header: true,
          liveRegion: true,
          child: Text(
            prompt.text,
            style: theme.textTheme.titleLarge!.copyWith(height: 1.35),
          ),
        ),
        gap,
        if (grade == null) ...[
          for (final option in prompt.options) ...[
            AnswerOption(
              option.label,
              selected: option.id == run.selected,
              onTap: run.frozen ? null : () => run.choose(option.id),
            ),
            const SizedBox(height: 12),
          ],
        ] else ...[
          _Feedback(
            grade,
            prompt.options.firstWhere((o) => o.id == run.selected).label,
          ),
          gap,
        ],
        if (run.failure != null) ...[
          ErrorState(failureText(t, run.failure!)),
          gap,
        ],
        if (run.busy)
          Center(child: LoadingState(t.start))
        else if (grade != null)
          ActionButton(
            grade.completed ? t.summaryAction : t.nextPrompt,
            onPressed: run.next,
          )
        else
          ActionButton(
            run.frozen ? t.retryAnswer : t.checkAnswer,
            onPressed: run.selected == null ? null : run.submit,
          ),
        TextButton(
          onPressed: run.busy ? null : () => _leave(t),
          child: Text(t.leavePractice),
        ),
      ],
    );
  }
}

class _Feedback extends StatelessWidget {
  const _Feedback(this.grade, this.chosen);
  final Grade grade;
  final String chosen;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final color = grade.correct ? colors.primary : colors.error;
    return Panel(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Semantics(
              liveRegion: true,
              header: true,
              child: Row(
                children: [
                  Icon(
                    grade.correct ? Icons.check_circle : Icons.cancel_outlined,
                    color: color,
                    size: 30,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      grade.correct ? t.right : t.wrong,
                      style: theme.textTheme.titleLarge!.copyWith(color: color),
                    ),
                  ),
                ],
              ),
            ),
            gap,
            Text(t.chosenLabel, style: theme.textTheme.labelLarge),
            Text(chosen),
            if (!grade.correct) ...[
              gap,
              Text(t.answerLabel, style: theme.textTheme.labelLarge),
              Text(grade.answer, style: theme.textTheme.titleMedium),
            ],
            const Divider(height: 32),
            Text(t.why, style: theme.textTheme.titleMedium),
            const SizedBox(height: 8),
            Text(
              grade.explanation,
              style: theme.textTheme.bodyLarge!.copyWith(height: 1.5),
            ),
            gap,
            Text(t.sources, style: theme.textTheme.titleMedium),
            for (final source in grade.sources) ...[
              const SizedBox(height: 8),
              Text(source.title, style: theme.textTheme.labelLarge),
              Text('${source.authority} · ${source.locator}'),
              SelectableText(
                source.url,
                style: TextStyle(color: colors.primary),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
