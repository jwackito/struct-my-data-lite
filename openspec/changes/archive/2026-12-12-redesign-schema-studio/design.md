# Design

## Context

The lite edition is server-rendered HTML with HTMX and inline JavaScript, no
build step, and one source of truth for schemas: the Pydantic code stored in
`pydantic_schema`. The redesign must fit that stack, keep light and dark themes,
and preserve per-user ownership checks.

## Decisions

### D1. Reuse `index.html` for the studio behind a `studio_mode` flag

Alternatives: a separate template, or a client-side router.

Why: the builder, field validation and code generation already live in
`index.html`; duplicating them in a second template would drift. A server flag
selects the studio layout and hides the upload form, and the existing script
runs in both modes.

Consequences: `index.html` stays monolithic for now; extracting the builder into
its own module is a follow-up.

### D2. Keep `pydantic_schema` as the only stored representation

Alternatives: store the builder tree as JSON next to the code, or as the primary
record.

Why: a second representation needs a migration, a reconciliation rule and a new
source of truth; the code already round-trips through the parser.

Consequences: every visual edit regenerates code; the code tab is the escape
hatch for anything the builder cannot express.

### D3. Synchronize tabs automatically and drop the manual buttons

Alternatives: keep "Refresh from builder" and "Import into builder", or sync on
every keystroke.

Why: manual sync caused drift and the buttons contradicted the two-tab model.
Switching to code regenerates from the builder; returning to the visual tab
parses with `from-code` in strict mode.

Consequences: invalid code keeps the user on the code tab with the line and
message instead of silently discarding it.

### D4. Instant validation in the builder

Alternatives: validate only on submit, or validate on blur.

Why: duplicates and invalid identifiers were discovered after a failed save or
extraction. Field names are checked against a Python identifier pattern and
against sibling names while typing; the schema counts as unsaved and save and
extract stay blocked until the tree is valid.

Consequences: invalid intermediate states are visible; the filter and counters
stay consistent with the rendered rows.

### D5. Small `SMDUI` component layer instead of native dialogs

Alternatives: keep `window.confirm`/`alert`, adopt a toast library, or build a
full component framework.

Why: native dialogs cannot be styled and look inconsistent across browsers; a
library adds a dependency and a build step. A ~150-line script provides
`toast`, `confirm` and `prompt` with `<dialog>`, focus handling and
`prefers-reduced-motion` support.

Consequences: call sites degrade to native dialogs when the script is missing;
the layer stays dependency-free.

### D6. Toasts top-right with a dynamic anchor

Alternatives: bottom-right (initial implementation), top-center, or a sticky
banner.

Why: bottom-right was easy to miss. Top-right sits in the reading path, but it
must clear the navigation and, on the studio, the schema toolbar so the save
button is never covered.

Consequences: the container measures the navigation or studio toolbar after
layout and on `i18n:changed`, and collapses to full width on small screens.

### D7. Flash the creation toast through `sessionStorage`

Alternatives: show the toast before redirecting, use a query parameter, or keep
the user on `/ui/schemas/new`.

Why: creating a schema redirects to its edit URL, so a toast created before the
navigation disappears with the page. A one-shot `sessionStorage` key shows the
translated message on the destination page and is removed immediately.

Consequences: the toast appears once and never again on reload; the message is
stored in the language active at save time.

### D8. Serve static assets with `no-cache`

Alternatives: rely on browser revalidation, or add content hashes and a build
step.

Why: a redesign is invisible when the browser keeps an old stylesheet. The
`no-cache, must-revalidate` header keeps the static-asset workflow while forcing
revalidation on every load.

Consequences: one conditional request per asset per page load; content hashing
is unnecessary for this app's size.

## Risks and Mitigations

- **Shared schemas edited by accident**: the studio hides delete and export for
  schemas the caller cannot edit and turns save into a private copy.
- **Unsaved-changes prompt on intentional navigation**: a single `allowUnload`
  flag suppresses the native prompt for save, duplicate, delete and back
  navigation after the in-app confirmation.
- **Code and builder divergence**: tab switches always regenerate or parse, and
  strict parsing surfaces syntax errors with line numbers.
- **Localization drift in dynamic controls**: generated options carry translation
  keys so they re-translate when dictionaries load or the language changes.
- **`index.html` growth**: the studio reuse keeps one builder for now; a module
  split is recorded as a follow-up rather than bundled here.
