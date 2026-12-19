import 'package:material_ui/material_ui.dart';

import '../l10n/strings.dart';

enum Destination {
  home('/', Icons.home_outlined, Icons.home_rounded),
  study('/study', Icons.menu_book_outlined, Icons.menu_book_rounded),
  test('/test', Icons.fact_check_outlined, Icons.fact_check_rounded),
  progress('/progress', Icons.bar_chart_outlined, Icons.bar_chart_rounded),
  profile('/profile', Icons.person_outline_rounded, Icons.person_rounded);

  const Destination(this.path, this.icon, this.activeIcon);
  final String path;
  final IconData icon, activeIcon;
  String label(Strings t) => switch (this) {
    home => t.home,
    study => t.study,
    test => t.test,
    progress => t.progress,
    profile => t.profile,
  };
}
