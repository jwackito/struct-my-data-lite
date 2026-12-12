import pytest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
APP = REPO_ROOT / "app"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_ui_js_route_serves_helpers(async_client):
    resp = await async_client.get("/ui.js")
    assert resp.status_code == 200
    assert "window.SMDUI" in resp.text
    assert "no-cache" in resp.headers.get("cache-control", "")

    css = await async_client.get("/app.css")
    assert css.status_code == 200
    assert "no-cache" in css.headers.get("cache-control", "")


def test_base_loads_ui_helpers():
    base = _read(APP / "templates" / "base.html")
    assert '<script src="/ui.js"></script>' in base


def test_ui_helpers_expose_toast_confirm_and_prompt():
    ui = _read(APP / "static" / "ui.js")
    assert "window.SMDUI" in ui
    assert "toast: toast" in ui
    assert "confirm: confirm" in ui
    assert "prompt: prompt" in ui
    assert "smd-dialog" in ui
    assert 'el("dialog", "smd-dialog")' in ui
    assert "smd-dialog-header" in ui
    assert "toast-icon" in ui
    assert 'document.querySelector(".studio-topbar")' in ui
    assert 'document.addEventListener("i18n:changed", repositionToasts)' in ui
    assert 'setAttribute("role", "status")' in ui
    assert 'evt.key === "Enter"' in ui


def test_app_css_has_design_tokens_and_components():
    css = _read(APP / "static" / "app.css")
    assert ":root" in css
    assert '[data-theme="dark"]' in css
    for token in ["--primary:", "--danger:", "--bg-surface:", "--radius-sm:"]:
        assert token in css
    assert "#smd-toast-container" in css
    assert "top: 1rem" in css
    assert ".toast-icon" in css
    assert ".toast.error" in css
    assert ".smd-dialog::backdrop" in css
    assert ".smd-dialog-header" in css
    assert ".smd-dialog-icon" in css
    assert "button.danger" in css


def test_schema_library_uses_ui_helpers():
    html = _read(APP / "templates" / "schemas.html")
    assert "window.SMDUI.toast" in html
    assert "window.SMDUI.prompt" in html
    assert "window.SMDUI.confirm" in html
    assert "window.prompt(" in html  # fallback only
    assert "window.confirm(" in html  # fallback only


def test_studio_uses_ui_helpers():
    html = _read(APP / "templates" / "index.html")
    assert "window.SMDUI.prompt" in html
    assert "window.SMDUI.confirm" in html
    assert "window.SMDUI.toast" in html
    assert "Unsaved changes" in html
