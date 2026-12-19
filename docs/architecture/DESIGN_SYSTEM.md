# CitizenPath mobile design system

The original two-peak trail mark uses a warm sun and a path through the mountains. The home illustration combines pines, lake reflections and a vermilion canoe. These are vector drawings in lib/design/landscape.dart. The app identifies itself as an independent study tool and uses no government crest, wordmark or official exam seal.

| English · light | Français · sombre |
|---|---|
| ![English home screen with lake illustration and study shortcuts](../screenshots/home-en.png) | ![Accueil en français avec illustration du lac et outils d’étude](../screenshots/home-fr-dark.png) |

These are 390 × 844 logical pixel Flutter widget renders at 2× with Roboto and Material Icons. Device fonts and safe areas may differ.

## Tokens

| Role | Light | Dark |
|---|---|---|
| Primary action | Pine #09594E | Mint #89E1C9 |
| App background | Snow #F5F7F6 | Night #0D1C20 |
| Panel | #FFFFFF | Dusk #172A2E |
| Main text | Ink #132F31 | Snow #F5F7F6 |
| Supporting text | #506466 | #B6C9C9 |
| Active navigation surface | #D8F2E9 | #194E46 |

Use maple #E4563F as a decorative accent. The three toolkit icons use mint, peach and lavender tiles with distinct pictograms and text. Selected navigation combines emphasis, icon shape, a filled background and selected semantics. Never use colour alone for meaning.

Spacing uses 4, 8, 12, 16, 24 and 32 logical pixels. The display heading is 36 with 1.08 line height. Titles use weight 700. Supporting text uses a 1.45 line height. Use theme roles and allow device text scaling. The hero has a 26-pixel radius, panels 22 and input borders 16.

## Components and accessibility

- ActionButton provides a filled, minimum 48-pixel control and an inverse variant on artwork. InputField accepts a caller-owned controller, a visible label, optional validation copy and obscured mode.
- Panel provides a clipped surface and subtle border. LoadingState announces its localized purpose. ErrorState supports a live message and optional retry. EmptyState pairs an icon with a semantic heading and explanation.
- The header wraps its controls. The main column scrolls, respects safe areas and caps content width at 650. At 760 logical pixels the bottom destinations move to a scrolling side list. On compact screens with enlarged type, icon-only destinations retain labels for screen readers and tooltips. Hero contrast increases with text scale.
- Use English and French ARB entries for all copy. Avoid text embedded in artwork. English is the fallback for unsupported languages. Verify longer French copy, both themes, text scaling and tap targets when changing layouts.

The [mobile README](../../mobile/README.md) documents render regeneration. Automated checks complement manual testing with VoiceOver, TalkBack, increased contrast, large text and native keyboard navigation before release.
