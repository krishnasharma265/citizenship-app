import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';
import '../../core/network/idempotency.dart';
import '../learning/state.dart';
import 'repository.dart';

final examRepositoryProvider = Provider<ExamRepository>(
  (ref) => ApiExams(ref.watch(sessionProvider)),
);

final examClockProvider = Provider<Duration Function()>((ref) {
  final watch = Stopwatch()..start();
  ref.onDispose(watch.stop);
  return () => watch.elapsed;
});

final examProvider = Provider<ExamController>((ref) {
  final owner = ref.watch(generationProvider);
  final session = ref.watch(sessionProvider);
  final controller = ExamController(
    ref.watch(examRepositoryProvider),
    ref.watch(examClockProvider),
    () => owner != null && session.activeGeneration == owner,
    () {
      ref.invalidate(dashboardProvider);
      ref.invalidate(countsProvider);
      ref.invalidate(progressRevisionProvider);
    },
  );
  ref.onDispose(controller.dispose);
  return controller;
});

enum ExamPage { home, instructions, question, review, confirm, results }

enum ExamNotice { changed, notSaved, savedRecovered }

class ExamController extends ChangeNotifier {
  ExamController(this.repo, this._clock, this._owned, this._sync);
  final ExamRepository repo;
  final Duration Function() _clock;
  final bool Function() _owned;
  final VoidCallback _sync;
  Timer? _timer;
  Duration _end = Duration.zero;
  Duration _retryAt = Duration.zero;
  bool _disposed = false, _reloadQueued = false;
  bool get _live => !_disposed && _owned();
  ExamPage page = ExamPage.home;
  ExamHome? overview;
  int offset = 0, index = 0;
  String locale = 'en';
  String? _creationKey;
  bool get creating => _creationKey != null;
  String? _opening;
  Attempt? attempt;
  Failure? error;
  ExamNotice? notice;
  bool busy = false, needsSync = false;
  bool get active => attempt?.status == ExamStatus.running;
  final marked = <int>{};
  String? pendingChoice;
  int? pendingPosition;
  int get remaining =>
      active ? (_end - _clock()).inMilliseconds.clamp(0, 1 << 50).toInt() : 0;
  int get seconds => (remaining + 999) ~/ 1000;
  bool get expired => active && remaining == 0;
  bool get editable =>
      active && !expired && !busy && !needsSync && !attempt!.unavailable;
  int get answered => attempt!.questions.where((q) => q.saved != null).length;
  void _emit() {
    if (_live) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _guard(Future<void> Function() operation) async {
    if (busy || !_live) return;
    busy = true;
    error = null;
    _emit();
    try {
      await operation();
    } catch (e) {
      if (!_live) return;
      error = e is Failure ? e : Failure.unexpected;
      if (active) needsSync = true;
      if (expired) {
        _retryAt =
            _clock() + Duration(seconds: error == Failure.throttled ? 60 : 12);
      }
    } finally {
      busy = false;
      if (_live) {
        _emit();
        if (_reloadQueued) {
          _reloadQueued = false;
          if (active) unawaited(reload());
        } else if (expired && _clock() >= _retryAt) {
          unawaited(finish(timeout: true));
        }
      }
    }
  }

  Future<void> home([int start = 0]) => _guard(() async {
    _timer?.cancel();
    attempt = null;
    _opening = null;
    _creationKey = null;
    overview = null;
    marked.clear();
    _clearPending();
    notice = null;
    needsSync = false;
    page = ExamPage.home;
    offset = start;
    _emit();
    final data = await repo.home(start);
    if (_live) overview = data;
  });

  void instructions(String language) {
    if (busy || page != ExamPage.home) return;
    locale = language;
    error = null;
    page = ExamPage.instructions;
    _emit();
  }

  void selectLanguage(String language) {
    if (!busy && !creating) {
      locale = language;
      _emit();
    }
  }

  Future<void> start() => _guard(() async {
    if (page != ExamPage.instructions) return;
    _creationKey ??= newRequestKey();
    final data = await repo.create(locale, _creationKey!);
    if (!_live) return;
    _creationKey = null;
    _accept(data);
  });

  Future<void> open(String id) => _guard(() async {
    _opening = id;
    final data = await repo.load(id);
    if (!_live) return;
    _opening = null;
    _accept(data);
  });

  void _clearPending() {
    pendingChoice = null;
    pendingPosition = null;
  }

  void _accept(Attempt data) {
    if (!_live) return;
    final previous = attempt;
    final fresh = previous?.id != data.id;
    if (fresh) {
      index = 0;
      marked.clear();
      notice = null;
    }
    attempt = data;
    needsSync = false;
    _clearPending();
    if (data.status != ExamStatus.running) {
      _timer?.cancel();
      _timer = null;
      page = ExamPage.results;
      if (data.status == ExamStatus.completed &&
          previous?.status != ExamStatus.completed) {
        _sync();
      }
      return;
    }
    // Only server samples establish the time budget. A periodic timer repaints
    // the clock, so skipped frames never add time to the attempt.
    final delta = data.deadline.difference(data.serverTime);
    _end = _clock() + (data.due ? Duration.zero : delta);
    _retryAt = Duration.zero;
    _timer ??= Timer.periodic(const Duration(seconds: 1), (_) {
      if (!_live) return;
      if (expired && !busy && _clock() >= _retryAt) {
        unawaited(finish(timeout: true));
      } else if (!expired || busy) {
        _emit();
      }
    });
    if (fresh || page == ExamPage.confirm) page = ExamPage.question;
    if (data.questions.isNotEmpty && index >= data.questions.length) index = 0;
    if (!fresh && previous!.version != data.version) {
      notice = ExamNotice.changed;
    }
  }

  Future<void> _reconcile() async {
    final position = pendingPosition;
    final choice = pendingChoice;
    final updated = await repo.load(attempt!.id);
    if (!_live) return;
    _accept(updated);
    if (position != null && active && updated.questions.isNotEmpty) {
      final saved = updated.questions
          .firstWhere((q) => q.position == position)
          .saved;
      notice = saved == choice
          ? ExamNotice.savedRecovered
          : ExamNotice.notSaved;
    }
  }

  Future<void> reload() {
    if (expired) return finish(timeout: true);
    return _guard(_reconcile);
  }

  void foreground() {
    if (!_live) return;
    if (busy) {
      _reloadQueued = true;
      return;
    }
    if (attempt != null) {
      needsSync = true;
      unawaited(reload());
    } else if (page == ExamPage.home) {
      unawaited(home(offset));
    }
  }

  Future<void> retry() {
    if (attempt != null) return reload();
    if (_opening != null) return open(_opening!);
    if (creating) return start();
    return home(offset);
  }

  Future<void> choose(String choice) async {
    if (!editable || page != ExamPage.question) return;
    final current = attempt!;
    final q = current.questions[index];
    if (q.saved == choice) return;
    pendingChoice = choice;
    pendingPosition = q.position;
    notice = null;
    await _guard(() async {
      try {
        final version = await repo.save(current, q, choice);
        if (!_live) return;
        if (version != current.version + 1) throw Failure.conflict;
        final questions = [...current.questions];
        questions[index] = (
          id: q.id,
          position: q.position,
          prompt: q.prompt,
          format: q.format,
          options: q.options,
          saved: choice,
        );
        attempt = (
          id: current.id,
          status: current.status,
          locale: current.locale,
          version: version,
          deadline: current.deadline,
          serverTime: current.serverTime,
          started: current.started,
          due: current.due,
          unavailable: current.unavailable,
          questions: questions,
          result: null,
          review: <ExamReview>[],
        );
        _clearPending();
      } on Failure catch (e) {
        // A lost PUT response is ambiguous. Never repeat it with a newer version.
        if (!_live ||
            expired ||
            e == Failure.unauthorized ||
            e == Failure.throttled) {
          rethrow;
        }
        await _reconcile();
      }
    });
  }

  void go(ExamPage target, [int? position]) {
    if (!editable) return;
    page = target;
    if (position != null) index = position;
    notice = null;
    _emit();
  }

  void flag() {
    if (!editable) return;
    if (!marked.remove(index)) marked.add(index);
    _emit();
  }

  Future<void> finish({bool timeout = false}) async {
    if (!active || busy) return;
    final current = attempt!;
    final automatic = timeout || expired;
    if (!automatic &&
        (needsSync || (!current.unavailable && page != ExamPage.confirm))) {
      return;
    }
    await _guard(() async {
      try {
        final finalView = await repo.submit(current, timeout: automatic);
        _accept(finalView);
        if (automatic && expired) {
          // A request may cross the deadline between the server lock and view.
          _retryAt = _clock() + const Duration(seconds: 1);
        }
      } on Failure catch (e) {
        if (e == Failure.conflict && !automatic && _live) {
          await _reconcile();
          notice = ExamNotice.changed;
        } else {
          rethrow;
        }
      }
    });
  }
}
