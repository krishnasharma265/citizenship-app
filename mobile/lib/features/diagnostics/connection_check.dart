import 'package:dio/dio.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/config/app_config.dart';
import '../../core/network/client.dart';
import '../../design/components.dart';
import '../../design/theme.dart';
import '../../l10n/strings.dart';

class ConnectionCheck extends ConsumerStatefulWidget {
  const ConnectionCheck({super.key});
  @override
  ConsumerState<ConnectionCheck> createState() => _CheckState();
}

class _CheckState extends ConsumerState<ConnectionCheck> {
  CancelToken? _pending;
  bool? _live;

  @override
  void dispose() {
    _pending?.cancel();
    super.dispose();
  }

  Future<void> _check() async {
    if (_pending != null ||
        ref.read(configProvider)?.environment != Environment.development) {
      return;
    }
    final token = CancelToken();
    setState(() {
      _pending = token;
      _live = null;
    });
    var live = false;
    try {
      live = await ref.read(clientProvider).live(token);
    } on Failure {
      live = false;
    }
    if (mounted) {
      setState(() {
        _live = live;
        _pending = null;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (ref.watch(configProvider)?.environment != Environment.development) {
      return const SizedBox.shrink();
    }
    final t = Strings.of(context)!;
    return Padding(
      padding: const EdgeInsets.only(top: Space.xl),
      child: Panel(
        child: Padding(
          padding: const EdgeInsets.all(Space.lg),
          child: Column(
            children: [
              Text(
                t.development,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: Space.md),
              if (_pending != null)
                LoadingState(t.checking)
              else if (_live == false)
                ErrorState(
                  t.offline,
                  action: ActionButton(t.retry, onPressed: _check),
                )
              else ...[
                if (_live == true)
                  Semantics(liveRegion: true, child: Text(t.online)),
                ActionButton(t.check, onPressed: _check),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
