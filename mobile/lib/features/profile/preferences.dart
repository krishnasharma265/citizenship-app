import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../diagnostics/connection_check.dart';
import '../learning/state.dart';
import '../learning/study.dart';
import '../progress/components.dart';
import 'repository.dart';
import 'security.dart';

class Preferences extends ConsumerWidget {
  const Preferences(this.view, {super.key});
  final String? view;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final owner = ref.watch(generationProvider);
    final info = view == 'info';
    if (!info && owner == null) return const SizedBox.shrink();
    return Column(
      key: ValueKey(owner),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (view != null)
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: BackButton(
              onPressed: () =>
                  context.go(owner == null ? '/welcome' : '/profile'),
            ),
          ),
        Semantics(
          header: true,
          child: Text(switch (view) {
            'security' => t.securityTitle,
            'delete' => t.deletionInfo,
            'info' => t.helpTitle,
            _ => t.profile,
          }, style: Theme.of(context).textTheme.headlineLarge),
        ),
        gap,
        if (info)
          _Information()
        else if (view == 'security')
          const SecurityPage()
        else if (view == 'delete')
          const DeletePage()
        else ...[
          Text(t.profileHint),
          gap,
          loadView(
            t,
            ref.watch(accountProvider),
            () => ref.invalidate(accountProvider),
            (account) => _Editor(account, key: ObjectKey(account)),
          ),
          loadView(
            t,
            ref.watch(dashboardProvider),
            () => ref.invalidate(dashboardProvider),
            (summary) => MetricPanel(t.learningSummary, Icons.insights, [
              LessonMeter(summary.overall),
              Text('${t.streak} · ${t.dayCount(summary.streak)}'),
              TextButton(
                onPressed: () => context.go('/progress'),
                child: Text(t.progressTitle),
              ),
            ]),
          ),
          const _Display(),
          Panel(
            child: Column(
              children: [
                for (final entry in [
                  (
                    Icons.shield_outlined,
                    t.securityTitle,
                    '/profile?view=security',
                  ),
                  (Icons.route_outlined, t.journey, '/study?guide=index'),
                  (Icons.help_outline, t.helpTitle, '/profile?view=info'),
                  (Icons.policy_outlined, t.legalTitle, '/profile?view=info'),
                  (
                    Icons.person_remove_outlined,
                    t.deletionInfo,
                    '/profile?view=delete',
                  ),
                ])
                  ListTile(
                    leading: Icon(entry.$1),
                    title: Text(entry.$2),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.go(entry.$3),
                  ),
              ],
            ),
          ),
          const ConnectionCheck(),
          gap,
          OutlinedButton.icon(
            onPressed: ref.read(sessionProvider).logout,
            icon: const Icon(Icons.logout),
            label: Text(t.logout),
          ),
        ],
      ],
    );
  }
}

class _Display extends ConsumerWidget {
  const _Display();
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    final mode = ref.watch(themeProvider);
    return MetricPanel(t.appearance, Icons.contrast, [
      Text(t.deviceNote),
      Text(t.deviceLocale, style: Theme.of(context).textTheme.titleMedium),
      OutlinedButton.icon(
        onPressed: () => ref
            .read(localeProvider.notifier)
            .toggle(Localizations.localeOf(context)),
        icon: const Icon(Icons.language),
        label: Text(t.otherLanguage),
      ),
      Wrap(
        spacing: 8,
        runSpacing: 4,
        children: [
          for (final item in {
            ThemeMode.system: t.systemTheme,
            ThemeMode.light: t.lightTheme,
            ThemeMode.dark: t.darkTheme,
          }.entries)
            ChoiceChip(
              label: Text(item.value),
              selected: mode == item.key,
              onSelected: (_) => ref.read(themeProvider.notifier).set(item.key),
            ),
        ],
      ),
      SwitchListTile(
        contentPadding: EdgeInsets.zero,
        title: Text(t.boldText),
        value: ref.watch(boldProvider),
        onChanged: ref.read(boldProvider.notifier).set,
      ),
      Text(t.boldNote),
      if (ref.watch(displayErrorProvider)) ErrorState(t.saveIssue),
    ]);
  }
}

class _Editor extends ConsumerStatefulWidget {
  const _Editor(this.account, {super.key});
  final Account account;
  @override
  ConsumerState<_Editor> createState() => _EditorState();
}

class _EditorState extends ConsumerState<_Editor> {
  late String locale = widget.account.locale;
  late String? region = widget.account.region;
  bool busy = false;
  Failure? error;
  Future<void> save() async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await ref
          .read(profileRepositoryProvider)
          .edit(widget.account.version, locale, region);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(Strings.of(context)!.profileUpdated)),
      );
      ref.invalidate(accountProvider);
    } catch (e) {
      if (mounted) {
        setState(() {
          busy = false;
          error = e is Failure ? e : Failure.unexpected;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final a = widget.account;
    final changed = a.locale != locale || a.region != region;
    return MetricPanel(t.accountTitle, Icons.person_outline, [
      Text(a.status == 'active' ? t.accountActive : t.accountUnknown),
      Text(
        '${t.accountId}\n${a.id}',
        style: Theme.of(context).textTheme.bodySmall,
      ),
      Text(t.accountLanguage, style: Theme.of(context).textTheme.titleMedium),
      Wrap(
        spacing: 8,
        children: [
          for (final code in ['en', 'fr'])
            ChoiceChip(
              label: Text(code == 'en' ? t.english : t.french),
              selected: locale == code,
              onSelected: busy ? null : (_) => setState(() => locale = code),
            ),
        ],
      ),
      Text(t.regionTitle, style: Theme.of(context).textTheme.titleMedium),
      DropdownButton<String>(
        itemHeight: null,
        isExpanded: true,
        value: region ?? '',
        items: [
          DropdownMenuItem(value: '', child: Text(t.noRegion)),
          for (final code in regions)
            DropdownMenuItem(value: code, child: Text(code)),
        ],
        onChanged: busy
            ? null
            : (value) => setState(() => region = value == '' ? null : value),
      ),
      if (error != null)
        ErrorState(
          error == Failure.conflict ? t.staleProfile : failureText(t, error!),
          action: ActionButton(
            t.refreshData,
            onPressed: () => ref.invalidate(accountProvider),
          ),
        ),
      if (busy)
        LoadingState(t.start)
      else
        ActionButton(
          t.saveProfile,
          onPressed: changed && error != Failure.conflict ? save : null,
        ),
    ]);
  }
}

class _Information extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Strings.of(context)!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        MetricPanel(t.brand, Icons.info_outline, [
          Text(t.appInfo),
          Text(t.disclaimer),
          Text(t.supportText),
          TextButton(
            onPressed: () => context.go('/study?guide=index'),
            child: Text(t.journey),
          ),
        ]),
        MetricPanel(t.legalTitle, Icons.policy_outlined, [
          Text(t.draftLabel, style: Theme.of(context).textTheme.titleMedium),
          for (final section in [
            (t.privacyTitle, t.privacyText),
            (t.termsTitle, t.termsText),
            (t.educationTitle, t.guideNote),
            (t.independenceTitle, t.disclaimer),
            (t.deletionInfo, t.deleteNote),
          ])
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: Text(section.$1),
              children: [Text(t.draftLabel), gap, Text(section.$2), gap],
            ),
        ]),
      ],
    );
  }
}
