import 'package:citizenpath/core/config/app_config.dart';
import 'package:citizenpath/core/network/client.dart';
import 'package:citizenpath/features/auth/session.dart';
import 'package:citizenpath/features/learning/repository.dart';
import 'package:flutter_test/flutter_test.dart';

import 'auth_fixture.dart';

// Explicit opt-in against the loopback API after test_study_history.
void main() {
  test(
    'published synthetic lessons and sources resolve in both languages',
    () async {
      final api = ApiClient(
        AppConfig.parse(
          environment: 'testing',
          backend: 'http://127.0.0.1:8001',
        ),
      );
      addTearDown(api.close);
      final session = Session(api, MemoryStore());
      addTearDown(session.dispose);
      final repo = ApiLearning(api, session);
      for (final locale in ['en', 'fr']) {
        Future<List<Section>> load(Level level, String? parent) =>
            repo.list((level: level, locale: locale, parent: parent));
        final chapters = await load(Level.chapter, null);
        var found = false;
        for (final chapter in chapters.where(
          (c) => c.pin.key.startsWith('synthetic8d-'),
        )) {
          for (final topic in await load(Level.topic, chapter.pin.key)) {
            final lessons = await load(Level.lesson, topic.pin.key);
            if (lessons.isEmpty) continue;
            final reading = await repo.read((
              lesson: lessons.first.pin,
              topic: topic.pin.key,
              locale: locale,
            ));
            expect(reading.references, isNotEmpty);
            expect(reading.body, isNotEmpty);
            found = true;
            break;
          }
        }
        expect(found, isTrue);
      }
    },
  );
}
