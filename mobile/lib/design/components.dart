import 'package:material_ui/material_ui.dart';

import 'theme.dart';

class ActionButton extends StatelessWidget {
  const ActionButton(
    this.label, {
    required this.onPressed,
    this.inverse = false,
    super.key,
  });
  final String label;
  final VoidCallback? onPressed;
  final bool inverse;
  @override
  Widget build(BuildContext context) => FilledButton(
    onPressed: onPressed,
    style: inverse
        ? FilledButton.styleFrom(
            backgroundColor: Colors.white,
            foregroundColor: Palette.ink,
          )
        : null,
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(child: Text(label, textAlign: TextAlign.center)),
        const SizedBox(width: Space.sm),
        const Icon(Icons.arrow_forward_rounded, size: 19),
      ],
    ),
  );
}

class InputField extends StatelessWidget {
  const InputField({
    required this.label,
    required this.controller,
    this.error,
    this.obscure = false,
    super.key,
  });
  final String label;
  final TextEditingController controller;
  final String? error;
  final bool obscure;
  @override
  Widget build(BuildContext context) => TextField(
    controller: controller,
    obscureText: obscure,
    enableSuggestions: !obscure,
    autocorrect: !obscure,
    decoration: InputDecoration(
      labelText: label,
      errorText: error,
      errorMaxLines: 4,
    ),
  );
}

class Panel extends StatelessWidget {
  const Panel({required this.child, super.key});
  final Widget child;
  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Material(
      color: colors.surface,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(22),
        side: BorderSide(color: colors.outlineVariant),
      ),
      child: child,
    );
  }
}

class LoadingState extends StatelessWidget {
  const LoadingState(this.label, {super.key});
  final String label;
  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: CircularProgressIndicator(semanticsLabel: label, strokeWidth: 3),
  );
}

class EmptyState extends StatelessWidget {
  const EmptyState({
    required this.icon,
    required this.title,
    required this.detail,
    super.key,
  });
  final IconData icon;
  final String title, detail;
  @override
  Widget build(BuildContext context) => Panel(
    child: Padding(
      padding: const EdgeInsets.all(Space.xl),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Icon(icon, color: Theme.of(context).colorScheme.primary, size: 40),
          const SizedBox(height: Space.lg),
          Semantics(
            header: true,
            child: Text(
              title,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleLarge,
            ),
          ),
          const SizedBox(height: Space.sm),
          Text(
            detail,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    ),
  );
}

class ErrorState extends StatelessWidget {
  const ErrorState(this.message, {this.action, super.key});
  final String message;
  final Widget? action;
  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      Semantics(
        liveRegion: true,
        child: Text(
          message,
          textAlign: TextAlign.center,
          style: TextStyle(color: Theme.of(context).colorScheme.error),
        ),
      ),
      if (action != null)
        Padding(
          padding: const EdgeInsets.only(top: Space.md),
          child: action,
        ),
    ],
  );
}
