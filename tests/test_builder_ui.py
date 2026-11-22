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
        "makeFieldDraggable",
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


def test_builder_enter_on_description_updates_field_count():
    script = _builder_script()
    start = script.index('descInput.addEventListener("keydown"')
    end = script.index("var toggleBtn", start)
    block = script[start:end]
    assert "updateFieldCount();" in block
    assert "maybeRefreshPreview();" in block
