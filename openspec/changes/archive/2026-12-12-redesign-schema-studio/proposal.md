# Proposal

## Why

Schema authoring and extraction shared a single screen: the visual builder, the
raw Pydantic code and the upload form lived together, so every extraction forced
users to build or edit the model first. There was no library for regular users,
no way to open a saved schema without editing it, and moving between the visual
builder and the code required manual "Refresh from builder" and "Import into
builder" buttons, which caused drift and confusion.

The UI also relied on browser-native dialogs and unstyled notifications, which
looked outdated and were easy to miss, and invalid field names were only caught
after submitting. This change separates the two tasks, adds a reusable schema
library and a dedicated studio, and gives the app its own accessible feedback
components.

## What Changes

- Add a schema library at `/ui/schemas` with list, create, edit, duplicate,
  export, delete, ownership metadata and read-only shared schemas.
- Add a schema studio at `/ui/schemas/new` and `/ui/schemas/{id}` with Visual
  and Python code tabs that synchronize automatically.
- Add additive JSON endpoints `/api/schemas`, `/api/schemas/{id}`,
  `to-code`, `from-code`, `validate` and `export` for the new surfaces.
- Validate field names while typing (required, identifier pattern, duplicates)
  and block save and extraction until fixed; show the field filter from four
  fields.
- Rework the extractor into a two-column workspace with a dropzone, file list,
  10 MB check, model capability badge and vision warning.
- Introduce light and dark design tokens plus `SMDUI.toast`, `SMDUI.confirm` and
  `SMDUI.prompt`, and replace native dialogs where they are available.
- Place toasts top-right, below the navigation or the studio toolbar, and show a
  single saved confirmation after creating a schema.
- Keep `pydantic_schema` as the single source of truth and serve static assets
  with `Cache-Control: no-cache`.

Out of scope: the extraction pipeline and LLM calls, database migrations, new
providers, admin page styling, batch screens and a JavaScript build step.

## Capabilities

### New Capabilities

- `ui-feedback`: design tokens and theming, toast notifications and accessible
  confirmation dialogs for the web UI.

### Modified Capabilities

- `schemas`: library and studio surfaces, automatic visual/code synchronization,
  instant builder validation and the conversion endpoints.
- `extraction`: extraction workspace layout, attachment picker and model
  capability hints.
- `i18n`: re-translation of dynamically created client controls.

## Impact

- Routes in `app/main.py`; templates `index.html`, `schemas.html` and `base.html`;
  new `app/static/ui.js`; design tokens in `app/static/app.css`.
- Both dictionaries in `app/i18n/`, and the UI, builder and library test suites.
- No database migration and no change to the sandbox or ownership checks; the
  existing `/schemas` JSON routes remain for compatibility.
