import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../learning/study.dart';
import '../progress/components.dart';
import 'repository.dart';

class Journey extends ConsumerWidget {
  const Journey(this.uri, {super.key});
  final Uri uri;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final locale = Localizations.localeOf(context).languageCode;
    final params = uri.queryParameters;
    final detail = params.containsKey('revision');
    final request = (
      locale: locale,
      pin: (
        key: params['guide']!,
        revision: int.tryParse(params['revision'] ?? '') ?? 0,
      ),
    );
    final list = guidesProvider(locale);
    final provider = guideProvider(request);
    void reload() {
      if (detail) {
        ref.invalidate(provider);
      } else {
        ref.invalidate(list);
      }
    }

    Widget content() {
      if (!detail) {
        return loadView(
          t,
          ref.watch(list),
          reload,
          (items) => MetricPanel(t.roadmap, Icons.route_outlined, [
            if (items.isEmpty) Text(t.noGuidance),
            for (final (index, item) in items.indexed)
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: Text(
                  '${index + 1}',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                title: Text(item.title),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => context.go(
                  Uri(
                    path: '/study',
                    queryParameters: {
                      'guide': item.pin.key,
                      'revision': '${item.pin.revision}',
                    },
                  ).toString(),
                ),
              ),
          ]),
        );
      }
      final data = ref.watch(provider);
      if (data.hasError && data.error == Failure.missing) {
        return ErrorState(
          t.guideGone,
          action: ActionButton(
            t.roadmap,
            onPressed: () => context.go('/study?guide=index'),
          ),
        );
      }
      return loadView(
        t,
        data,
        reload,
        (guide) => _Reader(guide, request, key: ObjectKey(guide)),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            BackButton(onPressed: () => context.go(studyBack(uri))),
            Expanded(
              child: Semantics(
                header: true,
                child: Text(
                  t.journey,
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
              ),
            ),
            IconButton(
              tooltip: t.refreshData,
              onPressed: reload,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        gap,
        Text(t.guideNote),
        gap,
        content(),
      ],
    );
  }
}

class _Reader extends ConsumerStatefulWidget {
  const _Reader(this.data, this.request, {super.key});
  final Guide data;
  final GuideRequest request;
  @override
  ConsumerState<_Reader> createState() => _ReaderState();
}

class _ReaderState extends ConsumerState<_Reader> {
  final checked = <(int, int)>{};
  bool busy = false;
  Future<void> open(Uri url) async {
    final t = Strings.of(context)!;
    if (busy) return;
    final accepted = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        title: Text(t.openOutside),
        content: Text(url.toString()),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(t.cancelAction),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(t.officialLink),
          ),
        ],
      ),
    );
    if (accepted != true || !mounted) return;
    setState(() => busy = true);
    try {
      final current = await ref
          .read(guidanceRepositoryProvider)
          .read(widget.request);
      if (!mounted) return;
      if (!current.steps.any((s) => s.link == url) &&
          !current.sources.any((s) => s.url == url.toString())) {
        throw Failure.missing;
      }
      if (!await ref.read(openOfficialProvider)(url)) throw StateError('open');
    } on Failure catch (e) {
      if (!mounted) return;
      if (e == Failure.missing) {
        ref.invalidate(guideProvider(widget.request));
      } else {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(failureText(t, e))));
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(t.linkFailure)));
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final data = widget.data;
    Widget link(Uri url) => OutlinedButton.icon(
      onPressed: busy ? null : () => open(url),
      icon: const Icon(Icons.open_in_new),
      label: Text('${t.officialLink}\n${url.host}'),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        MetricPanel(data.item.title, Icons.map_outlined, [
          Text(data.disclaimer),
          Text(t.checkNote),
        ]),
        for (final (i, step) in data.steps.indexed)
          MetricPanel(t.stepTitle(i + 1), Icons.flag_outlined, [
            Text(
              step.instruction,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            Text(t.documentList),
            for (final (j, label) in step.checklist.indexed)
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(label),
                controlAffinity: ListTileControlAffinity.leading,
                value: checked.contains((i, j)),
                onChanged: (value) => setState(() {
                  if (value == true) {
                    checked.add((i, j));
                  } else {
                    checked.remove((i, j));
                  }
                }),
              ),
            link(step.link),
          ]),
        MetricPanel(t.sources, Icons.source_outlined, [
          for (final source in data.sources) ...[
            Text(source.title, style: Theme.of(context).textTheme.titleMedium),
            Text('${source.authority} · ${source.locator}'),
            link(official(source.url)),
          ],
        ]),
      ],
    );
  }
}
