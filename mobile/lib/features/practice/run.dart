import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../auth/session.dart';
import '../learning/state.dart';
import 'repository.dart';

final practiceRepositoryProvider = Provider<PracticeRepository>(
  (ref) => ApiPractice(
    ref.watch(clientProvider),
    ref.watch(sessionProvider),
    ref.watch(generationProvider) != null,
  ),
);

final practiceHistoryProvider = FutureProvider.autoDispose
    .family<List<PastSession>, int>((ref, offset) {
      if (!ref.watch(memberProvider)) throw Failure.unauthorized;
      return ref.watch(practiceRepositoryProvider).history(offset);
    }, retry: (_, _) => null);

final runProvider = Provider<PracticeRun>((ref) {
  final generation = ref.watch(generationProvider);
  final session = ref.watch(sessionProvider);
  final run = PracticeRun(
    ref.watch(practiceRepositoryProvider),
    generation != null,
    () =>
        generation == session.activeGeneration &&
        (generation != null || session.state == SessionState.signedOut),
    () {
      ref.invalidate(practiceHistoryProvider);
      ref.invalidate(dashboardProvider);
      ref.invalidate(countsProvider);
      ref.invalidate(progressRevisionProvider);
    },
  );
  ref.onDispose(run.dispose);
  return run;
});

enum Stage { setup, question, feedback, summary, ended }

class PracticeRun extends ChangeNotifier {
  PracticeRun(this.repository, this.member, this._sameOwner, this._sync);
  final PracticeRepository repository;
  final bool member;
  final bool Function() _sameOwner;
  final VoidCallback _sync;
  Stage stage = Stage.setup;
  bool busy = false;
  Failure? failure;
  Turn? turn;
  String? selected;
  Grade? feedback;
  Submission? _pending;
  bool get frozen => busy || _pending != null;
  String? _guest;
  Timer? _expiry;
  bool _disposed = false;
  final _results = <String, bool>{};
  int get correct => _results.values.where((value) => value).length;
  int get graded => _results.length;

  bool get _live => !_disposed && _sameOwner();
  @override
  void dispose() {
    _disposed = true;
    _expiry?.cancel();
    _guest = null;
    super.dispose();
  }

  void _end(Failure reason) {
    _guest = null;
    _expiry?.cancel();
    feedback = null;
    _pending = null;
    turn = null;
    selected = null;
    stage = Stage.ended;
    failure = reason;
  }

  Future<void> _execute(Future<void> Function() operation) async {
    if (busy || !_live) return;
    busy = true;
    failure = null;
    notifyListeners();
    try {
      await operation();
    } on Failure catch (e) {
      if (!_live) return;
      if (e == Failure.withdrawn || e == Failure.missing) {
        _end(e);
      } else if (e == Failure.conflict && stage != Stage.setup) {
        _end(e);
        if (member) _sync();
      } else {
        failure = e;
      }
    } catch (_) {
      if (_live) failure = Failure.unexpected;
    } finally {
      busy = false;
      if (_live) notifyListeners();
    }
  }

  void _show(Turn next) {
    turn = next;
    feedback = null;
    selected = null;
    _pending = null;
    stage = next.prompt == null ? Stage.summary : Stage.question;
  }

  Future<void> start(Configuration config) => _execute(() async {
    if (stage != Stage.setup) return;
    final started = await repository.create(config);
    if (!_live) return;
    _guest = started.guest;
    if (!member) {
      _expiry = Timer(const Duration(hours: 2), () {
        if (!_live || stage == Stage.summary) return;
        _end(Failure.missing);
        notifyListeners();
      });
    }
    _show(started.turn);
  });

  void choose(String id) {
    if (frozen || stage != Stage.question) return;
    selected = id;
    notifyListeners();
  }

  Future<void> submit() => _execute(() async {
    if (stage != Stage.question || selected == null) return;
    final prompt = turn!.prompt!;
    final answer = _pending ??= Submission(turn!.session, prompt.id, selected!);
    final grade = await repository.submit(answer, _guest);
    if (!_live || stage == Stage.ended) return;
    _results[answer.revision] = grade.correct;
    _pending = null;
    feedback = grade;
    stage = Stage.feedback;
    if (member) _sync();
  });

  // A continuation GET must never discard a submission whose outcome is unknown.
  Future<void> revalidate() async {
    if (stage != Stage.question || frozen) return;
    await _execute(() async {
      final current = await repository.resume(turn!.session, _guest);
      if (!_live || stage == Stage.ended) return;
      if (current.prompt?.id != turn!.prompt?.id) {
        if (member) _sync();
        _show(current);
      }
    });
  }

  Future<void> next() => _execute(() async {
    if (stage != Stage.feedback) return;
    if (feedback!.completed) {
      stage = Stage.summary;
      _guest = null;
      _expiry?.cancel();
      return;
    }
    final updated = await repository.resume(turn!.session, _guest);
    if (_live && stage != Stage.ended) _show(updated);
  });

  Future<void> resume(PastSession past) => _execute(() async {
    if (!member || stage != Stage.setup) return;
    final current = await repository.resume(past.id, null);
    if (!_live) return;
    _results.addAll(past.results);
    _show(current);
  });

  void reset() {
    if (busy) return;
    if (member && _pending != null) _sync();
    _end(Failure.cancelled);
    _results.clear();
    stage = Stage.setup;
    failure = null;
    notifyListeners();
  }
}
