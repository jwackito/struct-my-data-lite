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
        "model-name",
        "builder-error",
        "advanced-toggle",
        "advanced-panel",
        "schema-code",
        "code-from-builder",
        "code-to-builder",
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
    assert (
        'defaultInput.style.display = NESTED[typeSelect.value] ? "none" : "";'
        in script
    )


def test_builder_enter_on_description_adds_and_focuses_sibling():
    script = _builder_script()
    assert 'descInput.addEventListener("keydown"' in script
    assert 'newRow.querySelector(".field-name").focus();' in script


def test_builder_generates_schema_code_from_collected_fields():
    script = _builder_script()
    assert "buildSchemaCode(currentModelName(), collectFields(fieldList))" in script


# --- Block B: layout and hierarchy -----------------------------------------


def test_builder_uses_schema_name_label():
    html = _html()
    assert 'data-i18n="Schema Name"' in html
    assert 'data-i18n="Model Name"' not in html


def test_builder_has_sticky_header():
    html = _html()
    assert 'id="builder-sticky"' in html
    assert ".builder-sticky" in html
    assert "position: sticky" in html


def test_builder_has_internal_scroll_area():
    html = _html()
    assert 'id="builder-scroll"' in html
    assert "overflow-y: auto" in html
    assert "calc(100vh" in html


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


def test_builder_nested_guides_indent_24px_per_level():
    html = _html()
    assert "border-left" in html
    for indent in ["margin-left: 24px", "margin-left: 1.5rem"]:
        if indent in html:
            break
    else:
        raise AssertionError("nested fields do not indent by 24px per level")
    # Nested rows must not add their own extra offset on top of the guide.
    assert ".field-row-nested {\n      margin-left" not in html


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
    assert (
        "defaultInput.disabled = isNested || (!optInput.checked && !defaultInput.value);"
        in script
    )
    assert 'optInput.addEventListener("change", syncDefaultVisibility);' in script
    assert "!defEl.disabled" in script


def test_builder_default_input_has_disabled_style():
    html = _html()
    assert ".field-default:disabled" in html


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
    end = script.index("\n      restoreBuilderState();", start)
    restore = script[start:end]
    assert 'fetch("/schemas/parse"' in restore
    assert "populateBuilder(data.model_name, data.fields)" in restore
    assert "seedDefaultBuilder()" in restore


def test_builder_restore_falls_back_to_manual_code():
    script = _builder_script()
    start = script.index("function restoreBuilderState(")
    end = script.index("restoreBuilderState();", start)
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
    end = script.index("\n      restoreBuilderState();", start)
    restore = script[start:end]
    guard = restore.index("if (!saved) {")
    assert "seedDefaultBuilder();" in restore[guard:]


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
