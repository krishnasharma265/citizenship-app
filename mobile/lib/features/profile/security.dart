import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../l10n/strings.dart';
import '../learning/study.dart';
import '../progress/components.dart';
import 'repository.dart';

Future<bool> confirm(BuildContext context, String title, String detail) async =>
    await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        title: Text(title),
        content: Text(detail),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(Strings.of(context)!.cancelAction),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(title),
          ),
        ],
      ),
    ) ??
    false;

class SecurityPage extends ConsumerStatefulWidget {
  const SecurityPage({super.key});
  @override
  ConsumerState<SecurityPage> createState() => _SecurityState();
}

class _SecurityState extends ConsumerState<SecurityPage> {
  final email = TextEditingController();
  bool busy = false, sent = false;
  Failure? error;
  bool revoking = false;
  @override
  void dispose() {
    email.dispose();
    super.dispose();
  }

  Future<void> recover() async {
    if (busy) return;
    final address = email.text.trim();
    setState(() {
      sent = false;
      error = null;
      revoking = false;
      busy = true;
    });
    try {
      if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(address)) {
        throw Failure.invalid;
      }
      await ref.read(profileRepositoryProvider).recover(address);
      if (!mounted) return;
      email.clear();
      sent = true;
    } catch (e) {
      error = e is Failure ? e : Failure.unexpected;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  String suffix(String id) => id.length <= 8 ? id : id.substring(id.length - 8);

  Future<void> revoke(List<DeviceSession> entries, {bool all = false}) async {
    if (busy) return;
    final t = Strings.of(context)!;
    final repo = ref.read(profileRepositoryProvider);
    if (!await confirm(
          context,
          all ? t.allSessions : t.endSession,
          all
              ? t.bulkNote
              : '${t.revokeNote}\n…${suffix(entries.single.id)}${entries.single.current ? ' · ${t.thisSession}' : ''}',
        ) ||
        !mounted) {
      return;
    }
    setState(() {
      error = null;
      revoking = true;
      busy = true;
    });
    try {
      await repo.revoke(entries);
      if (mounted) ref.invalidate(sessionsProvider);
    } catch (e) {
      error = e is Failure ? e : Failure.unexpected;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    final format = DateFormat.yMMMd(
      Localizations.localeOf(context).languageCode,
    ).add_Hms();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        MetricPanel(t.sessionList, Icons.devices, [
          Text(t.sessionNote),
          if (revoking && error != null)
            ErrorState('${failureText(t, error!)} ${t.checkSessions}'),
          if (busy && revoking) LoadingState(t.start),
          loadView(
            t,
            ref.watch(sessionsProvider),
            () => ref.invalidate(sessionsProvider),
            (entries) => Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (entries.isEmpty) Text(t.noSessions),
                for (final item in entries) ...[
                  const Divider(),
                  if (item.current)
                    Text(
                      t.thisSession,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  Text('${t.sessionStart} · ${format.format(item.started)}'),
                  Text(
                    '…${suffix(item.id)}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  OutlinedButton(
                    onPressed: busy ? null : () => revoke([item]),
                    child: Text(t.endSession),
                  ),
                ],
                if (entries.length > 1 && entries.any((e) => e.current))
                  FilledButton(
                    onPressed: busy ? null : () => revoke(entries, all: true),
                    child: Text(t.allSessions),
                  ),
              ],
            ),
          ),
          TextButton.icon(
            icon: const Icon(Icons.refresh),
            onPressed: busy
                ? null
                : () {
                    setState(() => error = null);
                    ref.invalidate(sessionsProvider);
                  },
            label: Text(t.refreshData),
          ),
        ]),
        MetricPanel(t.reset, Icons.lock_reset, [
          Text(t.recoverNote),
          TextField(
            controller: email,
            enabled: !busy,
            keyboardType: TextInputType.emailAddress,
            decoration: InputDecoration(labelText: t.email),
          ),
          if (sent) Semantics(liveRegion: true, child: Text(t.checkMail)),
          if (!revoking && error != null)
            ErrorState(
              error == Failure.invalid ? t.badEmail : failureText(t, error!),
            ),
          if (!revoking && busy)
            LoadingState(t.start)
          else
            ActionButton(t.recovery, onPressed: busy ? null : recover),
        ]),
      ],
    );
  }
}

class DeletePage extends ConsumerStatefulWidget {
  const DeletePage({super.key});
  @override
  ConsumerState<DeletePage> createState() => _DeleteState();
}

class _DeleteState extends ConsumerState<DeletePage> {
  final password = TextEditingController(), code = TextEditingController();
  bool agree = false, busy = false;
  Failure? error;
  @override
  void dispose() {
    password.dispose();
    code.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (!agree || busy) return;
    final t = Strings.of(context)!;
    final repo = ref.read(profileRepositoryProvider);
    if (password.text.isEmpty ||
        password.text.length > 256 ||
        code.text.isNotEmpty && !RegExp(r'^[0-9]{6}$').hasMatch(code.text)) {
      setState(() => error = Failure.invalid);
      return;
    }
    if (!await confirm(context, t.deleteConfirm, t.deleteNote) || !mounted) {
      return;
    }
    setState(() {
      busy = true;
      agree = false;
      error = null;
    });
    try {
      final pending = repo.delete(
        password.text,
        code.text.isEmpty ? null : code.text,
      );
      password.clear();
      code.clear();
      await pending;
    } catch (e) {
      error = e is Failure ? e : Failure.unexpected;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Strings.of(context)!;
    return MetricPanel(t.deleteTitle, Icons.person_remove_outlined, [
      Text(t.deleteNote),
      for (final field in [password, code])
        TextField(
          controller: field,
          enabled: !busy,
          autocorrect: false,
          enableSuggestions: false,
          obscureText: true,
          keyboardType: field == code
              ? TextInputType.number
              : TextInputType.visiblePassword,
          decoration: InputDecoration(
            labelText: field == code ? t.otpLabel : t.password,
          ),
        ),
      CheckboxListTile(
        contentPadding: EdgeInsets.zero,
        value: agree,
        title: Text(t.deleteAgree),
        onChanged: busy
            ? null
            : (value) => setState(() => agree = value == true),
      ),
      if (error != null)
        ErrorState(
          error == Failure.invalid
              ? t.wrongProof
              : error == Failure.throttled
              ? t.busyServer
              : t.deleteUncertain,
        ),
      if (busy)
        LoadingState(t.start)
      else
        FilledButton(
          style: FilledButton.styleFrom(
            backgroundColor: Theme.of(context).colorScheme.error,
            foregroundColor: Theme.of(context).colorScheme.onError,
          ),
          onPressed: agree ? submit : null,
          child: Text(t.deleteTitle),
        ),
    ]);
  }
}
