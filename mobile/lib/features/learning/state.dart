import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/providers.dart';
import '../../core/network/client.dart';

import 'repository.dart';

// Dependency invalidation discards both private aggregates and reading state
// when credentials change, even if the same provider scope serves another user.
final generationProvider = Provider<int?>((ref) {
  final session = ref.watch(sessionProvider);
  void changed() => ref.invalidateSelf();
  session.addListener(changed);
  ref.onDispose(() => session.removeListener(changed));
  return session.activeGeneration;
});

final memberProvider = Provider<bool>(
  (ref) => ref.watch(generationProvider) != null,
);

final learningProvider = Provider<LearningRepository>(
  (ref) => ApiLearning(ref.watch(clientProvider), ref.watch(sessionProvider)),
);
Duration? _noRetry(int _, Object error) => null;

final catalogueProvider = FutureProvider.autoDispose
    .family<List<Section>, Catalogue>((ref, request) {
      final link = ref.keepAlive();
      final timer = Timer(const Duration(minutes: 3), link.close);
      ref.onDispose(timer.cancel);
      return ref.watch(learningProvider).list(request);
    }, retry: _noRetry);

final readingProvider = FutureProvider.autoDispose.family<Reading, Detail>((
  ref,
  request,
) async {
  final reading = await ref.watch(learningProvider).read(request);
  if (ref.mounted) {
    final timer = Timer(
      reading.expires.difference(DateTime.now()),
      ref.invalidateSelf,
    );
    ref.onDispose(timer.cancel);
  }
  return reading;
}, retry: _noRetry);

final progressRevisionProvider = Provider<Object>((ref) {
  ref.watch(generationProvider);
  return Object();
});

final dashboardProvider = FutureProvider<Dashboard>((ref) {
  if (ref.watch(generationProvider) == null) throw Failure.unauthorized;
  return ref.watch(learningProvider).dashboard();
}, retry: _noRetry);
final countsProvider = FutureProvider.family<Map<String, Count>, Level>((
  ref,
  level,
) {
  if (ref.watch(generationProvider) == null) throw Failure.unauthorized;
  return ref.watch(learningProvider).counts(level);
}, retry: _noRetry);

typedef Place = ({String chapter, String topic, Section lesson});
typedef History = ({Place? last, Set<Pin> done});

class ReadingHistory extends Notifier<History> {
  @override
  History build() {
    ref.watch(generationProvider);
    return (last: null, done: <Pin>{});
  }

  void opened(Place place) => state = (last: place, done: state.done);
  Future<void> complete(Reading reading) async {
    final owner = ref.read(generationProvider);
    if (owner == null) throw Failure.unauthorized;
    await ref.read(learningProvider).complete(reading.id);
    if (!ref.mounted || owner != ref.read(generationProvider)) return;
    final pin = reading.item.pin;
    state = (last: state.last, done: {...state.done, pin});
    ref.invalidate(dashboardProvider);
    ref.invalidate(countsProvider);
    ref.invalidate(progressRevisionProvider);
  }
}

final historyProvider = NotifierProvider<ReadingHistory, History>(
  ReadingHistory.new,
);
