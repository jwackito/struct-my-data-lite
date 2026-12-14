"""Characterization tests for the schema builder UI.

The builder lives as inline JavaScript inside ``app/templates/index.html`` and
has no build step, so these tests pin the HTML/JS contract that the rest of the
builder relies on. They are intentionally string-based: they protect the
markup ids, CSS classes and function names that later refactors must keep (or
update deliberately).

Run together with the schema round-trip suite:

    python -m pytest -q tests/test_builder_ui.py tests/test_schema_roundtrip.py
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
INDEX_HTML = REPO_ROOT / "app" / "templates" / "index.html"


def _html() -> str:
    return INDEX_HTML.read_text(encoding="utf-8")


def _builder_script() -> str:
    """Return the inline builder script (the first <script> block)."""
    match = re.search(r"<script>(.*?)</script>", _html(), re.DOTALL)
    assert match, "inline builder script not found"
    return match.group(1)


def test_builder_core_elements_present():
    html = _html()
    for element_id in [
        "tab-builder",
        "field-list",
        "add-field",
        "builder-error",
        "advanced-panel",
        "schema-code",
        "template-select",
        "template-load",
        "template-save",
        "template-delete",
        "template-export",
        "template-import",
        "template-import-input",
    ]:
        assert f'id="{element_id}"' in html, f"missing #{element_id}"


def test_builder_supports_nested_fields():
    script = _builder_script()
    for token in [
        "nested-fields",
        "nested-add-field",
        "toggle-nested",
        "OBJECT_TYPES",
        "NESTED",
    ]:
        assert token in script, f"missing nested-field token: {token}"

    # Nested rows are collected recursively and regenerated from children.
    assert "field.children = collectFields(nc)" in script
    assert "addFieldFromData(c, level + 1, nc)" in script
    assert "scan(f.children || [])" in script


def test_builder_field_row_anatomy():
    script = _builder_script()
    for class_name in [
        "drag-handle",
        "toggle-nested",
        "field-name",
        "field-type",
        "field-optional",
        "field-default",
        "field-desc",
        "duplicate-field",
        "remove-field",
    ]:
        assert f'className = "{class_name}"' in script, f"missing .{class_name}"

    assert "field-row-nested" in script


def test_builder_js_contract():
    script = _builder_script()
    for function_name in [
        "createFieldRow",
        "addField",
        "addFieldFromData",
        "populateBuilder",
        "collectFields",
        "buildSchemaCode",
        "initSortable",
        "refreshRowLevels",
        "toggleEmptyState",
        "validateFieldName",
        "maybeRefreshPreview",
        "syncDefaultVisibility",
    ]:
        assert f"function {function_name}(" in script, (
            f"missing function: {function_name}"
        )


def test_builder_type_catalog_covers_scalars_and_composites():
    script = _builder_script()
    for type_id in ["str", "int", "float", "bool", "date", "datetime"]:
        assert f'["{type_id}",' in script, f"missing simple type: {type_id}"

    for list_type in [
        "List[str]",
        "List[int]",
        "List[float]",
        "List[bool]",
        "List[date]",
        "List[datetime]",
    ]:
        assert f'["{list_type}",' in script, f"missing list type: {list_type}"

    for composite in ["Object", "List[Object]"]:
        assert f'["{composite}",' in script, f"missing composite type: {composite}"


def test_builder_default_input_is_hidden_for_composite_types():
    script = _builder_script()
    assert "var editable = !isNested && (optInput.checked || hasValue);" in script
    assert 'defaultInput.style.display = editable ? "" : "none";' in script
    assert 'defaultPlaceholder.style.display = editable ? "none" : "";' in script


def test_builder_enter_on_description_adds_and_focuses_sibling():
    script = _builder_script()
    assert 'descInput.addEventListener("keydown"' in script
    assert 'newRow.querySelector(".field-name").focus();' in script


def test_builder_generates_schema_code_from_collected_fields():
    script = _builder_script()
    assert "buildSchemaCode(currentModelName(), collectFields(fieldList))" in script


# --- Block B: layout and hierarchy -----------------------------------------


def test_builder_keeps_schema_name_translation_without_the_input():
    html = _html()
    # The visible name input is gone: the schema class is derived from the
    # saved schema's name, but the translation key stays for compatibility.
    assert 'data-i18n="Schema Name"' not in html
    assert 'id="model-name"' not in html
    assert 'data-i18n="Model Name"' not in html


def test_builder_has_sticky_header():
    html = _html()
    assert 'id="builder-sticky"' in html
    assert ".builder-card-header" in html
    assert ".builder-scroll .field-header {" in html
    assert "position: sticky" in html


def test_builder_has_internal_scroll_area():
    html = _html()
    assert 'id="builder-scroll"' in html
    start = html.index(".builder-scroll {")
    end = html.index("}", start)
    block = html[start:end]
    assert "overflow-y: auto" in block
    assert "max-height: 55vh" in block
    assert "calc(100vh" not in block


def test_builder_has_secondary_toolbar():
    html = _html()
    for element_id in ["field-filter", "field-count", "collapse-all", "expand-all"]:
        assert f'id="{element_id}"' in html, f"missing #{element_id}"


def test_builder_sticky_header_contains_name_and_saved_schemas():
    html = _html()
    sticky = html.index('id="builder-sticky"')
    select = html.index('id="template-select"')
    scroll = html.index('id="builder-scroll"')
    assert sticky < select < scroll


def test_builder_js_supports_filter_count_and_collapse():
    script = _builder_script()
    for function_name in ["applyFieldFilter", "updateFieldCount", "setAllNested"]:
        assert f"function {function_name}(" in script, (
            f"missing function: {function_name}"
        )


def test_builder_i18n_has_block_b_keys():
    import json

    i18n_dir = REPO_ROOT / "app" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    es = json.loads((i18n_dir / "es.json").read_text(encoding="utf-8"))
    for key in [
        "Schema Name",
        "Filter fields...",
        "Collapse all",
        "Expand all",
        "Total fields",
    ]:
        assert key in en, f"missing en key: {key}"
        assert key in es, f"missing es key: {key}"


# --- Block C: row actions and tree visuals ---------------------------------


def test_builder_chevron_sits_before_field_name():
    script = _builder_script()
    chevron = script.index("row.appendChild(toggleBtn);")
    name = script.index("row.appendChild(nameInput);")
    assert chevron < name


def test_builder_chevron_uses_visibility_to_keep_column_alignment():
    script = _builder_script()
    assert 'toggleBtn.style.visibility = "hidden"' in script
    assert 'toggleBtn.style.visibility = "visible"' in script
    assert 'toggleBtn.style.display = "none"' not in script


def test_builder_nested_columns_stay_aligned_with_header():
    name_block = _css_block(r"\.field-row \.field-name")
    assert "padding-left: calc(0.5rem + 0.75rem * var(--depth" in name_block
    nested_block = _css_block(r"\.nested-fields")
    assert "margin-left: 1.5rem" not in nested_block
    assert "padding-left: 1rem" not in nested_block
    child_block = _css_block(r"\.nested-fields \.field-row")
    assert "padding-left: 0" in child_block
    assert "padding-right: 0" in child_block


def test_builder_js_tracks_nesting_depth_for_indent():
    script = _builder_script()
    assert 'style.setProperty("--depth"' in script


def test_builder_removes_redundant_move_arrows():
    script = _builder_script()
    assert 'className = "move-field"' not in script
    assert "function moveField" not in script
    assert 'window.t("Move up")' not in script
    assert 'window.t("Move down")' not in script


def test_builder_nested_add_label_names_parent_field():
    script = _builder_script()
    assert "function updateNestedAddLabel(" in script
    assert """window.t('+ Add sub-field in "{name}"', { name:""" in script
    assert 'nameInput.addEventListener("input", function () {' in script


def test_builder_duplicate_field_clones_children_recursively():
    script = _builder_script()
    for function_name in [
        "duplicateField",
        "rowToField",
        "uniqueSiblingName",
    ]:
        assert f"function {function_name}(" in script, (
            f"missing function: {function_name}"
        )
    assert "addFieldFromData(data" in script
    assert 'className = "duplicate-field"' in script


def test_builder_duplicate_avoids_sibling_name_collisions():
    script = _builder_script()
    assert 'base + "_copy"' in script


def test_builder_i18n_has_block_c_keys():
    import json

    i18n_dir = REPO_ROOT / "app" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    es = json.loads((i18n_dir / "es.json").read_text(encoding="utf-8"))
    for key in [
        '+ Add sub-field in "{name}"',
        "Duplicate field",
    ]:
        assert key in en, f"missing en key: {key}"
        assert key in es, f"missing es key: {key}"


# --- Block D: grid, smart defaults and keyboard flow -----------------------


def test_builder_rows_and_header_share_css_grid_columns():
    html = _html()
    assert ".field-row," in html
    assert "display: grid" in html
    assert html.count("grid-template-columns") >= 2
    assert "grid-column: 1 / -1" in html


def test_builder_header_matches_eight_column_grid():
    html = _html()
    header = html[html.index('class="field-header"') : html.index('id="field-list"')]
    assert header.count('class="fh-spacer"') >= 2
    assert "fh-actions" in html


def test_builder_row_actions_are_grouped_in_one_cell():
    script = _builder_script()
    assert 'actions.className = "field-actions"' in script
    assert "actions.appendChild(dupBtn)" in script
    assert "actions.appendChild(removeBtn)" in script
    assert "row.appendChild(actions)" in script


def test_builder_default_input_requires_optional_flag():
    script = _builder_script()
    assert 'var hasValue = defaultInput.value.trim() !== "";' in script
    assert "var editable = !isNested && (optInput.checked || hasValue);" in script
    assert 'optInput.addEventListener("change", syncDefaultVisibility);' in script
    assert 'defaultInput.addEventListener("change", syncDefaultVisibility);' in script
    assert "!defEl.disabled" in script


def test_builder_default_placeholder_has_muted_style():
    html = _html()
    start = html.index(".field-default-placeholder {")
    end = html.index("}", start)
    block = html[start:end]
    assert "text-align: center" in block
    assert "color: #cbd5e1" in block


def test_builder_row_inputs_use_border_box():
    html = _html()
    start = html.index(".field-row input, .field-row select {")
    end = html.index("}", start)
    assert "box-sizing: border-box;" in html[start:end]


def test_builder_header_labels_align_with_input_text():
    html = _html()
    assert "padding-left: calc(0.5rem + 1px);" in html
    assert ".field-header .fh-name," in html


def test_builder_enter_on_description_updates_field_count():
    script = _builder_script()
    start = script.index('descInput.addEventListener("keydown"')
    end = script.index("var toggleBtn", start)
    block = script[start:end]
    assert "updateFieldCount();" in block
    assert "maybeRefreshPreview();" in block


# --- Block H: internationalisation -----------------------------------------


def _builder_translation_keys() -> set[str]:
    import re

    script = _builder_script()
    return {
        m.group(2)
        for m in re.finditer(r"window\.t\(([\"'])(.+?)\1", script)
    }


def test_builder_i18n_keys_exist_in_both_languages():
    import json

    i18n_dir = REPO_ROOT / "app" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    es = json.loads((i18n_dir / "es.json").read_text(encoding="utf-8"))
    missing = sorted(
        key
        for key in _builder_translation_keys()
        if key not in en or key not in es
    )
    assert not missing, f"missing translations: {missing}"


def test_builder_refreshes_dynamic_labels_on_language_change():
    script = _builder_script()
    assert "function refreshBuilderI18n(" in script
    assert 'document.addEventListener("i18n:changed", refreshBuilderI18n);' in script
    for token in [
        'opt.title = window.t("Optional field")',
        'def.placeholder = window.t("default")',
        'desc.placeholder = window.t("Description")',
        'dup.title = window.t("Duplicate field")',
        'rm.title = window.t("Remove field")',
        "updateNestedAddLabel(row)",
        "updateAdvancedStatus();",
    ]:
        assert token in script, f"missing refresh token: {token}"


def test_builder_remove_button_has_accessible_label():
    script = _builder_script()
    assert 'removeBtn.title = window.t("Remove field")' in script
    assert 'removeBtn.setAttribute("aria-label", window.t("Remove field"))' in script


def test_i18n_js_dispatches_language_change_event():
    src = (REPO_ROOT / "app" / "static" / "i18n.js").read_text(encoding="utf-8")
    assert 'new CustomEvent("i18n:changed"' in src
    assert "document.dispatchEvent(" in src


def test_i18n_js_binds_htmx_listener_after_dom_ready():
    src = (REPO_ROOT / "app" / "static" / "i18n.js").read_text(encoding="utf-8")
    dom_ready = src.index('document.addEventListener("DOMContentLoaded"')
    htmx = src.index('document.body.addEventListener("htmx:afterSwap"')
    assert htmx > dom_ready, (
        "htmx:afterSwap listener must be registered after the body exists"
    )
    assert '\n  document.body.addEventListener("htmx:afterSwap"' not in src, (
        "htmx:afterSwap listener must not run at IIFE top level"
    )


def test_builder_loading_models_placeholder_is_translatable():
    assert '<option value="" data-i18n="Loading models...">' in _html()


def test_builder_refreshes_select_placeholders_on_language_change():
    script = _builder_script()
    start = script.index("function refreshBuilderI18n(")
    end = script.index('document.addEventListener("i18n:changed"', start)
    block = script[start:end]
    assert 'refreshSelectPlaceholder("model-select", "Select a model...")' in block
    assert (
        'refreshSelectPlaceholder("template-select", "Select a saved schema...")'
        in block
    )
    helper = script[script.index("function refreshSelectPlaceholder("):start]
    assert "placeholder.textContent = window.t(key)" in helper


def test_builder_refreshes_history_panel_on_language_change():
    script = _builder_script()
    assert 'htmx.ajax("GET", tab.getAttribute("hx-get"), { target: panel })' in script


def test_builder_delete_schema_button_has_accessible_label():
    html = _html()
    match = re.search(r"<button[^>]*id=\"template-delete\"[^>]*>", html)
    assert match, "template-delete button not found"
    tag = match.group(0)
    assert 'data-i18n-title="Delete saved schema"' in tag
    assert 'data-i18n-aria-label="Delete saved schema"' in tag


def test_i18n_js_translates_aria_labels():
    src = (REPO_ROOT / "app" / "static" / "i18n.js").read_text(encoding="utf-8")
    assert "data-i18n-aria-label" in src
    assert 'el.setAttribute("aria-label", t(aria))' in src


# --- Block E: intelligent filtering ---------------------------------------


def _filter_block() -> str:
    script = _builder_script()
    start = script.index("function applyFieldFilter(")
    end = script.index("function updateFieldCount(", start)
    return script[start:end]


def test_builder_filter_highlights_matching_inputs():
    block = _filter_block()
    assert "function markFilterHit(" in block
    assert 'classList.toggle("filter-hit", hit)' in block
    for target in ["name", "desc", "type"]:
        assert f"markFilterHit({target}, query)" in block


def test_builder_filter_clears_highlights_when_query_is_empty():
    block = _filter_block()
    assert "if (!query) {" in block
    start = block.index("if (!query) {")
    assert 'row.style.display = "";' in block[start:]


def test_builder_filter_expands_matching_ancestors():
    block = _filter_block()
    assert "if (childMatch) setRowExpanded(row, true);" in block


def test_builder_expand_all_skips_rows_hidden_by_filter():
    script = _builder_script()
    start = script.index("function setAllNested(")
    end = script.index("function refreshSelectPlaceholder(", start)
    block = script[start:end]
    assert 'var query = filterInput ? filterInput.value.trim().toLowerCase() : "";' in block
    assert 'if (row.style.display === "none") return;' in block


def test_builder_collapse_all_keeps_match_ancestors_open():
    script = _builder_script()
    start = script.index("function setAllNested(")
    end = script.index("function refreshSelectPlaceholder(", start)
    block = script[start:end]
    assert "if (!expanded && hasMatchingDescendant(row, query)) return;" in block


def test_builder_filter_highlight_styles_exist():
    html = _html()
    assert ".field-row .filter-hit {" in html
    assert '[data-theme="dark"] .field-row .filter-hit {' in html


# --- Block F2: schema string persisted in sessionStorage -------------------


def _save_block() -> str:
    script = _builder_script()
    start = script.index("function saveBuilderState(")
    end = script.index("function restoreBuilderState(", start)
    return script[start:end]


def test_builder_persists_schema_string_instead_of_field_tree():
    script = _builder_script()
    assert "smd_last_builder" not in script
    assert 'var BUILDER_STATE_KEY = "smd_last_schema";' in script
    save = _save_block()
    assert "sessionStorage.setItem(BUILDER_STATE_KEY, currentSchemaCode())" in save
    assert "function currentSchemaCode()" in script


def test_builder_restores_from_schema_string_through_parse():
    script = _builder_script()
    start = script.index("function restoreBuilderState(")
    end = script.index("\n      initSortable(fieldList);", start)
    restore = script[start:end]
    assert 'fetch("/schemas/parse"' in restore
    assert "populateBuilder(data.model_name, data.fields)" in restore
    assert "seedDefaultBuilder()" in restore


def test_builder_restore_falls_back_to_manual_code():
    script = _builder_script()
    start = script.index("function restoreBuilderState(")
    end = script.index("\n      initSortable(fieldList);", start)
    restore = script[start:end]
    assert "restoreManualCode(saved)" in restore


def test_builder_saves_before_switching_tabs():
    script = _builder_script()
    start = script.index("function switchTab(")
    end = script.index("document.querySelectorAll(\".tab\")", start)
    block = script[start:end]
    assert "saveBuilderState();" in block


def test_builder_debounces_saves_while_editing():
    script = _builder_script()
    assert "function scheduleBuilderSave()" in script
    assert "setTimeout(saveBuilderState, 300)" in script
    assert 'window.addEventListener("beforeunload", saveBuilderState)' in script


def test_builder_seeds_defaults_only_without_saved_schema():
    script = _builder_script()
    start = script.index("function restoreBuilderState(")
    end = script.index("\n      initSortable(fieldList);", start)
    restore = script[start:end]
    guard = restore.index("if (!saved) {")
    assert "seedDefaultBuilder();" in restore[guard:]


def test_builder_supports_schema_deep_links_and_new_schema_mode():
    script = _builder_script()
    assert "function applyInitialQuery(" in script
    assert 'params.get("schema")' in script
    assert 'params.get("new") === "1"' in script
    assert "restoreBuilderState().then(loadTemplateList).then(applyInitialQuery)" in script
    assert 'href="/?schema=' in _html() or "window.location.search" in script


# --- Block G1: SortableJS --------------------------------------------------


def test_sortablejs_is_vendored():
    vendor = REPO_ROOT / "app" / "static" / "vendor" / "sortable.min.js"
    assert vendor.exists(), "vendored SortableJS is missing"
    src = vendor.read_text(encoding="utf-8")
    assert len(src) > 40_000
    assert "Sortable" in src


def test_builder_loads_vendored_sortable():
    assert '<script src="/vendor/sortable.min.js"></script>' in _html()


def test_app_serves_vendored_sortable():
    main = (REPO_ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert '@app.get("/vendor/sortable.min.js")' in main
    assert "app/static/vendor/sortable.min.js" in main


def test_builder_uses_sortable_with_handles_and_nested_groups():
    script = _builder_script()
    assert "function initSortable(" in script
    assert "Sortable.create(" in script
    assert 'handle: ".drag-handle"' in script
    assert 'group: { name: "builder-fields", pull: true, put: true }' in script
    assert "fallbackOnBody: true" in script


def test_builder_replaces_manual_pointer_drag():
    script = _builder_script()
    assert "dragState" not in script
    assert "makeFieldDraggable" not in script
    assert "pointerdown" not in script


# --- Block G2: order persistence ------------------------------------------


def test_builder_collects_fields_in_dom_order():
    script = _builder_script()
    start = script.index("function collectFields(")
    end = script.index("function rowSearchText(", start)
    block = script[start:end]
    assert 'container.querySelectorAll(":scope > .field-row")' in block
    assert ".forEach(" in block


def test_sortable_move_refreshes_levels_and_persists():
    script = _builder_script()
    start = script.index("function initSortable(")
    end = script.index("function updateNestedAddLabel(", start)
    block = script[start:end]
    assert "function refreshRowLevels(" in block
    assert "refreshRowLevels(evt.item)" in block
    assert "maybeRefreshPreview()" in block
    assert "saveBuilderState()" in block


# --- Block H1: no untranslated markup or dialogs ---------------------------


BRAND_KEYS = {"Struct My Data"}


def test_builder_translates_every_markup_key():
    import json

    html = _html()
    keys = set(
        re.findall(r'data-i18n(?:-ph|-title|-aria-label)?="([^"]+)"', html)
    ) - BRAND_KEYS
    i18n_dir = REPO_ROOT / "app" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    es = json.loads((i18n_dir / "es.json").read_text(encoding="utf-8"))
    missing = sorted(k for k in keys if k not in en or k not in es)
    assert not missing, f"missing translations: {missing}"


def test_builder_dialogs_are_translated():
    script = _builder_script()
    assert not re.findall(r'\b(?:alert|confirm|prompt)\(\s*["\']', script)


def test_builder_dynamic_text_uses_translation_helper():
    script = _builder_script()
    literals = re.findall(r'\.textContent = "([^"]*[A-Za-z]{3,}[^"]*)"', script)
    assert not literals, f"hardcoded dynamic text: {literals}"


# --- Block J: visual hierarchy (card, compact header, sticky columns) ------


def test_builder_uses_card_container():
    html = _html()
    card = html.index('class="builder-card"')
    sticky = html.index('id="builder-sticky"')
    scroll = html.index('id="builder-scroll"')
    assert card < sticky < scroll
    start = html.index(".builder-card {")
    end = html.index("}", start)
    block = html[start:end]
    for token in [
        "border: 1px solid #e2e8f0",
        "border-radius: 12px",
        "box-shadow",
        "overflow: hidden",
    ]:
        assert token in block


def test_builder_header_is_compact_and_two_rows():
    html = _html()
    header = html[html.index('id="builder-sticky"') : html.index('id="builder-scroll"')]
    assert 'class="builder-header-row"' in header
    assert 'id="model-name"' not in header
    assert 'class="schema-picker"' in header
    assert 'id="template-select"' in header
    assert 'class="builder-tools"' in header
    assert 'id="field-filter"' in header
    assert "builder-tools-actions" in header
    assert (
        header.index('class="schema-picker"')
        < header.index('id="template-select"')
        < header.index('id="template-load"')
        < header.index('class="templates-row"')
    )
    assert header.index('id="field-filter"') < header.index("builder-tools-actions")


def test_builder_header_labels_are_visually_hidden():
    html = _html()
    assert ".sr-only {" in html
    assert 'class="saved-schemas-label sr-only"' in html


def test_builder_help_is_a_caption_above_the_card():
    html = _html()
    assert html.index('class="builder-help"') < html.index('class="builder-card"')


def test_builder_column_header_is_sticky_and_uppercase():
    html = _html()
    start = html.index(".builder-scroll .field-header {")
    end = html.index("}", start)
    block = html[start:end]
    for token in [
        "position: sticky",
        "top: 0",
        "backdrop-filter",
        "border-bottom: 1px solid",
        "text-transform: uppercase",
        "letter-spacing",
    ]:
        assert token in block


def test_builder_rows_use_bottom_borders_and_hover():
    html = _html()
    start = html.index(".field-row {")
    end = html.index("}", start)
    block = html[start:end]
    assert "border-bottom: 1px solid" in block
    assert "padding:" in block
    assert ".field-row:hover {" in html


def test_builder_secondary_buttons_are_outlined():
    html = _html()
    start = html.index(".btn-secondary {")
    end = html.index("}", start)
    block = html[start:end]
    assert "background: #fff" in block
    assert "border: 1px solid" in block
    assert "color: #334155" in block


def test_builder_add_field_is_link_style():
    html = _html()
    assert 'class="builder-add"' in html
    start = html.index(".builder-add {")
    end = html.index("}", start)
    block = html[start:end]
    assert "background: transparent" in block
    assert "color: #2563eb" in block


def test_builder_nested_tree_indent():
    html = _html()
    start = html.index(".nested-fields {")
    end = html.index("}", start)
    block = html[start:end]
    assert "grid-column: 1 / -1" in block
    assert "margin-left: 1.5rem" not in block
    assert "padding-left: 1rem" not in block
    # Indentation lives inside the name cell so the other columns keep the
    # same x position as the sticky column headers.
    name_block = _css_block(r"\.field-row \.field-name")
    assert "var(--depth" in name_block


def test_builder_default_cell_has_dash_placeholder():
    script = _builder_script()
    assert 'className = "field-default-placeholder"' in script
    assert 'defaultPlaceholder.textContent = "\\u2014";' in script
    assert "row.appendChild(defaultPlaceholder);" in script


def test_builder_keeps_imported_default_for_required_field():
    script = _builder_script()
    assert "var hasValue = defaultInput.value.trim() !== \"\";" in script
    assert "optInput.checked || hasValue" in script


def test_builder_hidden_default_is_not_collected():
    script = _builder_script()
    assert 'defEl.style.display !== "none"' in script


def test_builder_optional_header_key_is_translated():
    import json

    i18n_dir = REPO_ROOT / "app" / "i18n"
    for lang, expected in (("en", "Optional"), ("es", "Opcional")):
        data = json.loads((i18n_dir / f"{lang}.json").read_text(encoding="utf-8"))
        assert data.get("Optional") == expected
    assert 'data-i18n="Optional"' in _html()


def test_builder_card_has_dark_theme_overrides():
    html = _html()
    assert '[data-theme="dark"] .builder-card {' in html
    assert '[data-theme="dark"] .builder-card-header {' in html
    assert '[data-theme="dark"] .field-default-placeholder {' in html


# --- Block K: header legibility and action colours --------------------------


def _css_block(selector_pattern: str) -> str:
    match = re.search(selector_pattern + r"\s*\{([^}]*)\}", _html())
    assert match, f"rule not found: {selector_pattern}"
    return match.group(0)


def _grid_columns() -> list[str]:
    match = re.search(r"grid-template-columns:\s*([^;]+);", _html())
    assert match, "grid-template-columns not found"
    return re.findall(r"minmax\([^)]*\)|\S+", match.group(1))


def test_builder_optional_header_column_fits_full_label():
    columns = _grid_columns()
    assert len(columns) == 8, columns
    optional = int(columns[4].replace("px", ""))
    assert optional >= 64, f"optional column too narrow: {columns[4]}"
    assert columns[5].startswith("minmax(130px"), columns[5]


def test_builder_header_labels_wrap_instead_of_truncating():
    block = _css_block(r"\.field-header span")
    assert "white-space: normal" in block
    assert "text-overflow: ellipsis" not in block
    assert "line-height:" in block


def test_builder_load_button_uses_primary_style():
    html = _html()
    assert re.search(
        r'<button[^>]*id="template-load"[^>]*class="btn-primary"', html
    ), "Load button must use btn-primary"
    block = _css_block(r"\.btn-primary")
    assert "background: #2563eb" in block
    assert "color: #fff" in block
    hover = _css_block(r"\.btn-primary:hover")
    assert "#1d4ed8" in hover


def test_builder_delete_button_is_solid_danger():
    html = _html()
    sizing = _css_block(r"\.templates-row \.btn-danger")
    assert "transparent" not in sizing
    assert "background" not in sizing
    block = _css_block(r"(?m)^    \.btn-danger")
    assert "background: #dc2626" in block
    assert "color: #fff" in block
    hover = _css_block(r"\.btn-danger:hover")
    assert "#b91c1c" in hover
    dark = _css_block(r'\[data-theme="dark"\] \.btn-danger')
    assert "#dc2626" in dark


def test_builder_saved_schemas_select_wide_enough():
    block = _css_block(r"(?m)^    \.schema-picker select")
    assert "min-width: 260px" in block
    assert "max-width: 340px" in block


def test_builder_schema_picker_groups_select_and_load_on_the_left():
    block = _css_block(r"\.schema-picker")
    assert "display: flex" in block
    assert "align-items: center" in block
    tools = _css_block(r"(?m)^    \.templates-row")
    assert "margin-left: auto" in tools


def test_builder_schema_picker_stacks_at_narrow_widths():
    html = _html()
    start = html.index("@media (max-width: 719px)")
    block = html[start : start + 500]
    assert ".schema-picker {" in block
    assert ".templates-row {" in block
    assert "flex: 1 1 100%" in block
    assert "margin-left: 0" in block


def test_builder_js_derives_the_model_class_from_the_schema_name():
    script = _builder_script()
    assert "var builderModelName" in script
    assert "modelNameInput" not in script
    assert "function schemaNameToClassName(" in script
    assert 'normalize("NFD")' in script
    assert 'className = "Schema" + className' in script
    assert 'return "ExtractedData"' in script


def test_builder_selecting_a_schema_loads_and_confirms_replacement():
    script = _builder_script()
    assert "function loadSelectedTemplate(" in script
    assert (
        'document.getElementById("template-select").addEventListener("change"'
        in script
    )
    assert "loadSelectedTemplate(" in script
    assert (
        'window.confirm(window.t("This will replace the current fields. Continue?"))'
        in script
    )
    assert "sel.value = opts.previousId" in script
    assert "schemaNameToClassName(result.schema.name)" in script


def test_builder_save_derives_the_class_from_the_prompted_name():
    script = _builder_script()
    assert "var className = schemaNameToClassName(name.trim())" in script
    assert "builderModelName = className" in script


def test_builder_confirms_replacement_only_when_fields_changed():
    script = _builder_script()
    assert "var cleanBuilderSignature = null" in script
    assert "var forceBuilderDirty = false" in script
    assert "function builderFieldSnapshot(" in script
    assert "function builderSignature(" in script
    assert "function markBuilderClean(" in script
    assert "function markBuilderDirty(" in script
    assert "function builderHasChanges(" in script
    assert "if (builderHasChanges() &&" in script
    assert 'fieldList.querySelector(".field-row") &&' not in script

    snapshot = script[script.index("function builderFieldSnapshot(") :]
    snapshot = snapshot[: snapshot.index("function builderSignature(")]
    assert 'name: nameEl ? nameEl.value : ""' in snapshot
    assert "children: nested ? builderFieldSnapshot(nested) : []" in snapshot


def test_builder_resets_the_change_baseline_after_loads_and_saves():
    script = _builder_script()
    populate = script[script.index("function populateBuilder(") :]
    populate = populate[: populate.index("function toggleEmptyState(")]
    assert "markBuilderClean();" in populate

    seed = script[script.index("function seedDefaultBuilder(") :]
    seed = seed[: seed.index("function restoreManualCode(")]
    assert "markBuilderClean();" in seed

    save = script[script.index('document.getElementById("template-save")') :]
    save = save[: save.index('document.getElementById("template-copy")')]
    assert "markBuilderClean();" in save

    imported = script[script.index("function applyCodeToBuilder(") :]
    imported = imported[: imported.index("function switchTab(")]
    assert "markBuilderDirty();" in imported


def test_builder_shows_confirmation_after_saving_schema():
    script = _builder_script()
    save = script[script.index('document.getElementById("template-save")') :]
    save = save[: save.index('document.getElementById("template-copy")')]
    assert (
        'alert(window.t("Schema saved: {name}", { name: name.trim() }))' in save
    )


def test_builder_save_confirmation_is_translated():
    import json

    i18n_dir = REPO_ROOT / "app" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    es = json.loads((i18n_dir / "es.json").read_text(encoding="utf-8"))
    key = "Schema saved: {name}"
    assert en[key] == "Schema saved: {name}"
    assert es[key] == "Esquema guardado: {name}"


def test_builder_has_instant_name_validation_and_blocks_save():
    html = _html()
    script = _builder_script()
    assert 'id="builder-validation"' in html
    assert "novalidate" in html
    assert "nameInput.required = true" in script
    assert 'nameInput.pattern = "[a-zA-Z_][a-zA-Z0-9_]*"' in script
    assert "function builderHasInvalidFields(" in script
    assert "function updateBuilderValidationState(" in script
    assert "There are invalid field names." in script
    assert "Fix invalid field names before saving." in script
    save = script[script.index("function saveStudioSchema(") :]
    save = save[: save.index("function duplicateStudioSchema(")]
    assert "builderHasInvalidFields()" in save


def test_builder_filter_appears_from_four_fields():
    script = _builder_script()
    block = script[script.index("function updateFieldCount(") :]
    block = block[: block.index("function setAllNested(")]
    assert "count >= 4" in block
    assert "filterInput.style.display" in block


def test_builder_optional_header_does_not_wrap():
    block = _css_block(r"\.field-header \.fh-opt")
    assert "white-space: nowrap" in block


def test_builder_supports_studio_mode():
    script = _builder_script()
    assert "window.SMD_STUDIO =" in script
    assert "window.SMD_STUDIO_SCHEMA =" in script
    assert "var STUDIO = window.SMD_STUDIO;" in script
    assert "function initStudioMode(" in script
    assert "function saveStudioSchema(" in script
    assert "function studioHasChanges(" in script
    assert "function updateStudioBadge(" in script
    assert 'var method = canEdit ? "PUT" : "POST";' in script
    assert "window.location.href = \"/ui/schemas/\" + data.id;" in script


def test_builder_type_options_are_translatable():
    script = _builder_script()
    start = script.index("function createTypeOptions(")
    block = script[start : start + 500]
    assert 'opt.setAttribute("data-i18n", t[1]);' in block


def test_creating_a_schema_flashes_toast_on_the_edit_page():
    script = _builder_script()
    assert (
        'sessionStorage.setItem("smd_flash_toast", window.t("Schema saved"));'
        in script
    )

    init = script[script.index("function initStudioMode(") :]
    init = init[: init.index("function saveStudioSchema(")]
    assert 'sessionStorage.getItem("smd_flash_toast")' in init
    assert "window.SMDUI.toast(flash)" in init


def test_studio_skips_unload_guard_on_intentional_navigation():
    script = _builder_script()
    assert "var allowUnload = false;" in script

    start = script.index('window.addEventListener("beforeunload", function (evt) {')
    block = script[start : start + 240]
    assert "if (!allowUnload && studioHasChanges())" in block

    for marker in (
        'window.location.href = "/ui/schemas/" + data.id;',
        'window.location.href = "/ui/schemas";',
    ):
        positions = []
        pos = script.find(marker)
        while pos != -1:
            positions.append(pos)
            pos = script.find(marker, pos + 1)
        assert positions, f"missing navigation: {marker}"
        for pos in positions:
            before = script[max(0, pos - 400) : pos]
            assert "allowUnload = true;" in before, (
                f"navigation {marker} at {pos} does not suppress the unload guard"
            )


def test_builder_code_sync_uses_strict_from_code_endpoint():
    script = _builder_script()
    start = script.index("function applyCodeToBuilder(")
    block = script[start : start + 1600]
    assert 'fetch("/api/schemas/from-code"' in block
    assert "Line {line}: {message}" in block


def test_builder_replace_confirmation_is_translated():
    import json

    i18n_dir = REPO_ROOT / "app" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    es = json.loads((i18n_dir / "es.json").read_text(encoding="utf-8"))
    key = "This will replace the current fields. Continue?"
    assert en[key] == key
    assert es[key] == "Se reemplazarán los campos actuales. ¿Continuar?"


def test_builder_nested_rows_share_the_header_grid():
    html = _html()
    assert ".field-row-nested {" not in html, (
        "nested rows must not override the shared grid"
    )
    assert ".field-row-nested input, .field-row-nested select {" in html
