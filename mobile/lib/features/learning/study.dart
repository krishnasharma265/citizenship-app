import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../design/theme.dart';
import '../../l10n/strings.dart';
import 'repository.dart';
import 'state.dart';

const gap = SizedBox(height: Space.lg);

String studyPath({String? chapter, String? topic, Pin? lesson}) => Uri(
  path: '/study',
  queryParameters: {
    'chapter': ?chapter,
    'topic': ?topic,
    if (lesson != null) ...{
      'lesson': lesson.key,
      'revision': '${lesson.revision}',
    },
  },
).toString();

String studyBack(Uri uri) {
  final q = uri.queryParameters;
  if (q.containsKey('guide')) {
    return q.containsKey('revision') ? '/study?guide=index' : '/study';
  }
  if (q.containsKey('lesson')) {
    return studyPath(chapter: q['chapter'], topic: q['topic']);
  }
  if (q.containsKey('topic')) return studyPath(chapter: q['chapter']);
  if (q.containsKey('chapter')) return '/study';
  return '/';
}

String failureText(Strings t, Object error) => switch (error) {
  Failure.offline || Failure.timeout => t.offline,
  Failure.missing || Failure.conflict => t.unavailableLesson,
  Failure.throttled => t.busyServer,
  Failure.unauthorized => t.expired,
  _ => t.serviceError,
};

Widget loadView<T>(
  Strings t,
  AsyncValue<T> value,
  VoidCallback retry,
  Widget Function(T) render,
) => value.when(
  skipLoadingOnRefresh: false,
  skipLoadingOnReload: false,
  data: render,
  loading: () => Center(child: LoadingState(t.start)),
  error: (error, _) => ErrorState(
    failureText(t, error),
    action: ActionButton(t.retry, onPressed: retry),
  ),
);

class Study extends ConsumerWidget {
  const Study(this.uri, {super.key});
  final Uri uri;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final member = ref.watch(memberProvider);
    final q = uri.queryParameters;
    final chapter = q['chapter'], topic = q['topic'], lesson = q['lesson'];
    final level = topic != null
        ? Level.lesson
        : chapter != null
        ? Level.topic
        : Level.chapter;
    final locale = Localizations.localeOf(context).languageCode;
    final request = (locale: locale, level: level, parent: topic ?? chapter);
    final list = catalogueProvider(request);
    final data = ref.watch(list);
    final counts = member && level != Level.lesson
        ? ref.watch(countsProvider(level))
        : null;
    final heading = switch (level) {
      Level.chapter => t.chapters,
      Level.topic => t.topics,
      _ => t.lessons,
    };
    void refresh() {
      ref.invalidate(list);
      if (counts != null) ref.invalidate(countsProvider(level));
      if (lesson != null) ref.invalidate(readingProvider);
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            if (chapter != null || !member)
              BackButton(onPressed: () => context.go(studyBack(uri))),
            Expanded(
              child: Semantics(
                header: true,
                child: Text(
                  lesson == null ? heading : t.library,
                  style: Theme.of(context).textTheme.headlineLarge,
                ),
              ),
            ),
            IconButton(
              onPressed: refresh,
              tooltip: t.refreshData,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        gap,
        if (chapter == null)
          OutlinedButton.icon(
            onPressed: () => context.go('/study?guide=index'),
            icon: const Icon(Icons.route_outlined),
            label: Text(t.journey),
          ),
        if (!member &&
            ref.read(sessionProvider).failure == Failure.unauthorized)
          Semantics(liveRegion: true, child: Text(t.expired)),
        if (!member)
          TextButton.icon(
            onPressed: () => context.go('/welcome'),
            icon: const Icon(Icons.lock_outline),
            label: Text(t.guestHint),
          ),
        if (counts?.hasError == true)
          TextButton(
            onPressed: () => ref.invalidate(countsProvider(level)),
            child: Text('${t.progressUnavailable} · ${t.retry}'),
          ),
        loadView(t, data, refresh, (items) {
          if (lesson != null) {
            final index = items.indexWhere(
              (item) =>
                  item.pin.key == lesson &&
                  item.pin.revision == int.tryParse(q['revision'] ?? ''),
            );
            if (index < 0 || chapter == null || topic == null) {
              return ErrorState(t.unavailableLesson);
            }
            return _Reader(
              key: ValueKey((uri, locale, member)),
              place: (chapter: chapter, topic: topic, lesson: items[index]),
              locale: locale,
              items: items,
              index: index,
            );
          }
          if (items.isEmpty) {
            return EmptyState(
              icon: Icons.auto_stories_outlined,
              title: heading,
              detail: t.studyEmpty,
            );
          }
          return _Listing(
            key: ValueKey((uri, locale)),
            items: items,
            counts: counts?.asData?.value,
            level: level,
            chapter: chapter,
            topic: topic,
          );
        }),
      ],
    );
  }
}

class _Listing extends ConsumerStatefulWidget {
  const _Listing({
    super.key,
    required this.items,
    required this.counts,
    required this.level,
    required this.chapter,
    required this.topic,
  });
  final List<Section> items;
  final Map<String, Count>? counts;
  final Level level;
  final String? chapter, topic;
  @override
  ConsumerState<_Listing> createState() => _ListingState();
}

class _ListingState extends ConsumerState<_Listing> {
  String query = '';
  bool unfinished = false;
  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final done = ref.watch(historyProvider).done;
    final canFilter = widget.counts != null;
    final visible = widget.items.where((item) {
      if (!item.title.toLowerCase().contains(query)) return false;
      if (!canFilter || !unfinished) return true;
      final count = widget.counts?[item.pin.key];
      return count != null && count.completed < count.total;
    });
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextField(
          onChanged: (value) =>
              setState(() => query = value.toLowerCase().trim()),
          decoration: InputDecoration(
            labelText: t.searchTitles,
            prefixIcon: const Icon(Icons.search),
          ),
        ),
        gap,
        if (canFilter)
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: FilterChip(
              label: Text(t.unfinished),
              selected: unfinished,
              onSelected: (value) => setState(() => unfinished = value),
            ),
          ),
        if (visible.isEmpty) Text(t.noResults),
        for (final item in visible)
          Padding(
            padding: const EdgeInsets.only(bottom: Space.md),
            child: Panel(
              child: Builder(
                builder: (context) {
                  final count = widget.counts?[item.pin.key];
                  final finished = widget.level == Level.lesson
                      ? done.contains(item.pin)
                      : count != null &&
                            count.total > 0 &&
                            count.total == count.completed;
                  return ListTile(
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 10,
                    ),
                    leading: Icon(
                      finished
                          ? Icons.check_circle
                          : widget.level == Level.lesson
                          ? Icons.article_outlined
                          : Icons.menu_book_outlined,
                      color: Theme.of(context).colorScheme.primary,
                    ),
                    title: Text(
                      item.title,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    subtitle: count != null
                        ? Text(t.lessonCount(count.completed, count.total))
                        : finished
                        ? Text(t.doneLesson)
                        : null,
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.go(switch (widget.level) {
                      Level.chapter => studyPath(chapter: item.pin.key),
                      Level.topic => studyPath(
                        chapter: widget.chapter,
                        topic: item.pin.key,
                      ),
                      _ => studyPath(
                        chapter: widget.chapter,
                        topic: widget.topic,
                        lesson: item.pin,
                      ),
                    }),
                  );
                },
              ),
            ),
          ),
      ],
    );
  }
}

class _Reader extends ConsumerStatefulWidget {
  const _Reader({
    super.key,
    required this.place,
    required this.locale,
    required this.items,
    required this.index,
  });
  final Place place;
  final String locale;
  final List<Section> items;
  final int index;
  @override
  ConsumerState<_Reader> createState() => _ReaderState();
}

class _ReaderState extends ConsumerState<_Reader> {
  bool saving = false;
  Failure? error;
  Detail get request => (
    locale: widget.locale,
    lesson: widget.place.lesson.pin,
    topic: widget.place.topic,
  );

  Future<void> save(Reading reading) async {
    if (saving) return;
    setState(() {
      saving = true;
      error = null;
    });
    try {
      await ref.read(historyProvider.notifier).complete(reading);
    } on Failure catch (e) {
      if (mounted) setState(() => error = e);
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final theme = Theme.of(context);
    final reader = readingProvider(request);
    final result = ref.watch(reader);
    final done = ref.watch(historyProvider).done.contains(request.lesson);
    final member = ref.watch(memberProvider);
    void jump(int index) => context.go(
      studyPath(
        chapter: widget.place.chapter,
        topic: widget.place.topic,
        lesson: widget.items[index].pin,
      ),
    );
    if (error == Failure.missing || error == Failure.conflict) {
      return ErrorState(
        t.unavailableLesson,
        action: ActionButton(
          t.library,
          onPressed: () {
            ref.invalidate(catalogueProvider);
            context.go('/study');
          },
        ),
      );
    }
    return loadView(t, result, () => ref.invalidate(reader), (reading) {
      if (member && ref.read(historyProvider).last != widget.place) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (mounted && ref.read(memberProvider)) {
            ref.read(historyProvider.notifier).opened(widget.place);
          }
        });
      }
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              reading.item.title,
              style: theme.textTheme.headlineLarge,
            ),
          ),
          gap,
          SelectableText(
            reading.body,
            style: theme.textTheme.bodyLarge!.copyWith(
              fontSize: 19,
              height: 1.65,
            ),
          ),
          gap,
          Semantics(
            header: true,
            child: Text(t.sources, style: theme.textTheme.titleLarge),
          ),
          gap,
          for (final source in reading.references) ...[
            Panel(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(source.title, style: theme.textTheme.titleMedium),
                    Text('${source.authority} · ${source.locator}'),
                    const SizedBox(height: 8),
                    SelectableText(
                      source.url,
                      style: TextStyle(color: theme.colorScheme.primary),
                    ),
                  ],
                ),
              ),
            ),
            gap,
          ],
          if (error != null) ErrorState(failureText(t, error!)),
          if (member)
            if (done)
              ListTile(
                leading: const Icon(Icons.check_circle),
                title: Text(t.doneLesson),
              )
            else if (saving)
              Center(child: LoadingState(t.start))
            else
              ActionButton(
                error == null ? t.finishLesson : t.retry,
                onPressed: () => save(reading),
              ),
          gap,
          if (widget.index + 1 < widget.items.length)
            OutlinedButton(
              onPressed: () => jump(widget.index + 1),
              child: Text(t.nextLesson),
            ),
          if (widget.index > 0)
            TextButton(
              onPressed: () => jump(widget.index - 1),
              child: Text(t.previousLesson),
            ),
        ],
      );
    });
  }
}
