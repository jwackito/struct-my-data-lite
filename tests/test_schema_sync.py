import pytest

REGISTER = {"email": "sync@example.com", "password": "password123"}


async def _register(client):
    resp = await client.post("/auth/register", json=REGISTER)
    assert resp.status_code == 200
    return resp


@pytest.mark.asyncio
async def test_to_code_builds_code_and_sanitizes_model_name(async_client):
    await _register(async_client)

    resp = await async_client.post(
        "/api/schemas/to-code",
        json={
            "model_name": "factura proveedor 2026",
            "fields": [
                {"name": "total", "type": "float"},
                {"name": "notas", "type": "str", "optional": True},
            ],
        },
    )
    assert resp.status_code == 200
    code = resp.json()["code"]
    assert "class FacturaProveedor2026(BaseModel):" in code
    assert "total: float" in code
    assert "notas: Optional[str] = None" in code


@pytest.mark.asyncio
async def test_to_code_rejects_invalid_field_names(async_client):
    await _register(async_client)
    resp = await async_client.post(
        "/api/schemas/to-code",
        json={"model_name": "Broken", "fields": [{"name": "bad name", "type": "str"}]},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_from_code_parses_pep604_and_builtin_generics(async_client):
    await _register(async_client)
    code = (
        "from pydantic import BaseModel\n\n"
        "class Item(BaseModel):\n"
        "    sku: str\n\n"
        "class Order(BaseModel):\n"
        "    name: str | None\n"
        "    tags: list[str]\n"
        "    items: list[Item]\n"
    )
    resp = await async_client.post(
        "/api/schemas/from-code", json={"pydantic_schema": code}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["model_name"] == "Order"
    fields = {f["name"]: f for f in data["fields"]}
    assert fields["name"]["type"] == "str"
    assert fields["name"]["optional"] is True
    assert fields["tags"]["type"] == "List[str]"
    assert fields["items"]["type"] == "List[Object]"
    assert fields["items"]["children"][0]["name"] == "sku"


@pytest.mark.asyncio
async def test_from_code_reports_syntax_line(async_client):
    await _register(async_client)
    resp = await async_client.post(
        "/api/schemas/from-code",
        json={"pydantic_schema": "class Broken(BaseModel):\n    value: "},
    )
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert detail["line"] == 2
    assert "syntax" in detail["message"].lower() or "invalid" in detail["message"].lower()


@pytest.mark.asyncio
async def test_from_code_rejects_unsupported_types(async_client):
    await _register(async_client)
    code = "from pydantic import BaseModel\n\nclass Data(BaseModel):\n    extra: dict\n"
    resp = await async_client.post(
        "/api/schemas/from-code", json={"pydantic_schema": code}
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_from_code_rejects_non_none_union(async_client):
    await _register(async_client)
    code = "from pydantic import BaseModel\n\nclass Data(BaseModel):\n    value: str | int\n"
    resp = await async_client.post(
        "/api/schemas/from-code", json={"pydantic_schema": code}
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_validate_endpoint_returns_errors(async_client):
    await _register(async_client)
    valid = await async_client.post(
        "/api/schemas/validate",
        json={"pydantic_schema": "class X(BaseModel):\n    value: str"},
    )
    assert valid.status_code == 200
    assert valid.json()["valid"] is True

    invalid = await async_client.post(
        "/api/schemas/validate",
        json={"pydantic_schema": "class X(BaseModel):\n    value: "},
    )
    assert invalid.status_code == 200
    payload = invalid.json()
    assert payload["valid"] is False
    assert payload["errors"][0]["line"] == 2
