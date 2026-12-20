# Administration design system

The staff workspace uses navy navigation, teal actions, a Canadian landscape illustration and a neutral reading surface. Tailwind utilities handle spacing and grid layout. [Theme variables](../../admin/src/style.css) define surface, text, border, muted text and accent pairs. Only the theme preference and a failed-logout flag may persist locally.

- The overview identifies the staff role, available work area and own sessions. Unavailable metrics remain explicitly unavailable. Planned links show scope only.
- Navigation collapses below 1024 CSS pixels. The drawer makes background controls inert, moves focus to its close button and accepts Escape. The account disclosure opens a native confirmation dialog. Cancel leaves the session active.
- React Hook Form and Zod enforce labeled email, password and authenticator fields. Errors use alerts. Pending controls disable repeated submissions. Status text accompanies badges and loading feedback.
- The session table exposes column headers and a label. Only abbreviated session identifiers are shown. Search matches the visible ID or localized date. Filters separate current and other sessions. Pagination uses five rows per page. Empty results and network errors have distinct messages.
- The theme button identifies its destination. Visible focus indicators and accessible names support keyboard users. Desktop Chrome and a 360 × 740 viewport were exercised. Screen-reader, forced-colour, zoom, additional browser and independent accessibility review remain open.

## Learning workspace

Four content-type controls use pressed states. Tables keep bilingual titles together, identify each revision and separate editorial state from learner visibility. A keyboard-focusable scrolling region retains all columns on narrow screens. Side-by-side language fields stack on small displays. Each reference picker searches exact revisions and displays pinned parent labels. Preview uses escaped React text nodes with preserved line breaks. Announced results distinguish validation from saving. Discard, submission and withdrawal reuse the native confirmation dialog.
