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
    assert "f.children = collectFields(nc)" in script
    assert "addFieldFromData(c, level + 1, nc)" in script
    assert "scan(f.children || [])" in script


def test_builder_field_row_anatomy():
    script = _builder_script()
    for class_name in [
        "drag-handle",
        "field-name",
        "field-type",
        "field-optional",
        "field-default",
        "field-desc",
        "move-field",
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
