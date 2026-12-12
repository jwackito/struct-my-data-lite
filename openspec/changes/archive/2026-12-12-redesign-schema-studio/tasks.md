# Tasks

## 1. Schema library

- [x] 1.1 Serve an authenticated library at `/ui/schemas` with own and shared schemas, owner metadata and read-only state; verify with `python -m pytest -q tests/test_schema_library.py`.
- [x] 1.2 Add `/api/schemas` and `/api/schemas/{id}` aliases while keeping the existing `/schemas` JSON routes; verify with `python -m pytest -q tests/test_schemas.py tests/test_main.py`.
- [x] 1.3 Expose create, edit, duplicate, export and delete actions with deep links `?schema=` and `?new=1`; verify the page actions in the browser and `python -m pytest -q tests/test_schema_library.py`.
- [x] 1.4 Add the "Schemas" navigation entry for every authenticated user; verify with `python -m pytest -q tests/test_nav.py`.

## 2. Schema studio

- [x] 2.1 Render the studio at `/ui/schemas/new` and `/ui/schemas/{id}` from `index.html` behind `studio_mode`; verify with `python -m pytest -q tests/test_builder_ui.py`.
- [x] 2.2 Save new and existing schemas with `POST` and `PUT`, redirecting to the edit URL after a create; verify with `python -m pytest -q tests/test_builder_ui.py`.
- [x] 2.3 Fork shared schemas into a private copy on save and hide delete and export when the caller cannot edit; verify with `python -m pytest -q tests/test_schema_library.py tests/test_builder_ui.py`.
- [x] 2.4 Show the saved state badge, discard-changes dialog and one-shot saved toast after a create; verify in the browser and with `python -m pytest -q tests/test_builder_ui.py`.

## 3. Visual and code synchronization

- [x] 3.1 Generate code when switching from the visual tab to the code tab and remove the manual refresh/import buttons; verify with `python -m pytest -q tests/test_builder_ui.py tests/test_template.py`.
- [x] 3.2 Parse code when returning to the visual tab through strict `from-code`, keeping the code tab active with line and message on failure; verify with `python -m pytest -q tests/test_builder_ui.py`.
- [x] 3.3 Add `to-code`, `from-code` and `validate` endpoints with structured `422` errors; verify with `python -m pytest -q tests/test_schema_sync.py tests/test_main.py`.
- [x] 3.4 Support `Optional`, `| None` and `list[...]` in the strict parser; verify with `python -m pytest -q tests/test_schema_parser.py`.

## 4. Extractor workspace

- [x] 4.1 Lay out the extractor as two columns on wide viewports and stacked on narrow ones; verify in the browser at 960px and 460px.
- [x] 4.2 Add the dropzone with file list, remove action and 10 MB check before submit; verify in the browser and with `python -m pytest -q tests/test_template.py`.
- [x] 4.3 Show the model capability badge, the vision warning and the disabled extract reason; verify with `python -m pytest -q tests/test_template.py`.

## 5. Design system and feedback

- [x] 5.1 Add light and dark design tokens for colors, surfaces, borders, radii and shadows; verify with `python -m pytest -q tests/test_ui.py`.
- [x] 5.2 Implement `SMDUI.toast`, `SMDUI.confirm` and `SMDUI.prompt` over `<dialog>` with focus handling and reduced-motion support; verify with `python -m pytest -q tests/test_ui.py`.
- [x] 5.3 Migrate the library and studio call sites to `SMDUI` and position toasts top-right below the navigation or studio toolbar; verify in both themes and with `python -m pytest -q tests/test_ui.py`.
- [x] 5.4 Serve `/app.css`, `/ui.js` and `/i18n.js` with `Cache-Control: no-cache`; verify with `python -m pytest -q tests/test_ui.py`.

## 6. Localization and validation

- [x] 6.1 Validate field names while typing (required, identifier pattern, duplicates) and block save and extract until fixed; verify with `python -m pytest -q tests/test_builder_ui.py`.
- [x] 6.2 Show the field filter from four fields and keep the optional header on one line; verify with `python -m pytest -q tests/test_builder_ui.py`.
- [x] 6.3 Re-translate dynamically created controls, such as field type options, when dictionaries load or the language changes; verify in Spanish and English and with `python -m pytest -q tests/test_i18n.py`.
- [x] 6.4 Add every new UI string to both dictionaries; verify with `python -m pytest -q tests/test_i18n.py`.

## 7. Verification

- [x] 7.1 Run the narrow suites after each task and the full suite before archiving: `docker compose exec -T app python -m pytest -q`.
- [x] 7.2 Check light and dark themes, Spanish and English, and mobile and desktop widths in the browser; confirm no console errors on the library, studio and extractor pages.

## Workflow follow-up

- Archive this change in the completing PR with `openspec archive redesign-schema-studio --yes`.
- Merge with a merge commit and keep the per-file commit trail.
