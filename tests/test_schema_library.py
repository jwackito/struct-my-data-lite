import pytest

REGISTER = {"email": "library@example.com", "password": "password123"}
VALID_CODE = "class Base(BaseModel):\n    x: int"


async def _register(client, email="library@example.com"):
    resp = await client.post(
        "/auth/register", json={"email": email, "password": "password123"}
    )
    assert resp.status_code == 200
    return resp.json()


async def _create(client, name="Base", code=VALID_CODE):
    resp = await client.post(
        "/api/schemas", json={"name": name, "pydantic_schema": code}
    )
    assert resp.status_code == 200
    return resp.json()


@pytest.mark.asyncio
async def test_api_schemas_alias_lists_ownership_metadata(async_client):
    await _register(async_client)
    await _create(async_client, name="Movie")

    resp = await async_client.get("/api/schemas")
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "Movie"
    assert row["can_edit"] is True
    assert row["owner_name"] == "library"
    assert row["updated_at"]


@pytest.mark.asyncio
async def test_api_shared_schemas_are_read_only(async_client):
    owner = await async_client.post(
        "/auth/register",
        json={"email": "owner@example.com", "password": "password123"},
    )
    owner_headers = {"Authorization": f"Bearer {owner.json()['token']}"}
    created = await async_client.post(
        "/api/schemas",
        json={"name": "Shared", "pydantic_schema": VALID_CODE},
        headers=owner_headers,
    )
    schema_id = created.json()["id"]
    published = await async_client.put(
        f"/api/schemas/{schema_id}",
        json={"is_public": True},
        headers=owner_headers,
    )
    assert published.status_code == 200

    other = await async_client.post(
        "/auth/register",
        json={"email": "other@example.com", "password": "password123"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['token']}"}
    shared = await async_client.get("/api/schemas/shared", headers=other_headers)
    assert shared.status_code == 200
    rows = shared.json()
    assert [r["id"] for r in rows] == [schema_id]
    assert rows[0]["can_edit"] is False
    assert rows[0]["owner_name"] == "owner"


@pytest.mark.asyncio
async def test_duplicate_own_schema_gets_unique_name(async_client):
    await _register(async_client)
    created = await _create(async_client, name="Dup")

    first = await async_client.post(f"/api/schemas/{created['id']}/duplicate")
    assert first.status_code == 200
    assert first.json()["name"] == "Dup_copia"

    second = await async_client.post(f"/api/schemas/{created['id']}/duplicate")
    assert second.status_code == 200
    assert second.json()["name"] == "Dup_copia_2"


@pytest.mark.asyncio
async def test_duplicate_with_explicit_name_and_conflict(async_client):
    await _register(async_client)
    created = await _create(async_client, name="Dup")
    await _create(async_client, name="Taken")

    copied = await async_client.post(
        f"/api/schemas/{created['id']}/duplicate", json={"name": "Copia"}
    )
    assert copied.status_code == 200
    assert copied.json()["name"] == "Copia"

    conflict = await async_client.post(
        f"/api/schemas/{created['id']}/duplicate", json={"name": "Taken"}
    )
    assert conflict.status_code == 409


@pytest.mark.asyncio
async def test_schema_save_validates_python(async_client):
    await _register(async_client)

    invalid = await async_client.post(
        "/api/schemas",
        json={"name": "Bad", "pydantic_schema": "class Bad(BaseModel):\n    x: "},
    )
    assert invalid.status_code == 422

    created = await _create(async_client, name="Good")
    broken = await async_client.put(
        f"/api/schemas/{created['id']}",
        json={"pydantic_schema": "import os\nclass Bad(BaseModel):\n    x: int"},
    )
    assert broken.status_code == 422

    unchanged = await async_client.get(f"/api/schemas/{created['id']}")
    assert unchanged.json()["pydantic_schema"] == VALID_CODE


@pytest.mark.asyncio
async def test_schema_studio_new_page(async_client):
    await _register(async_client)
    resp = await async_client.get("/ui/schemas/new")
    assert resp.status_code == 200
    html = resp.text
    assert 'id="studio-topbar"' in html
    assert 'id="studio-name"' in html
    assert 'id="studio-status"' in html
    assert 'id="studio-save"' in html
    assert 'id="studio-duplicate"' in html
    assert 'id="studio-export"' in html
    assert 'id="studio-delete"' in html
    assert 'data-tab="code"' in html
    assert "window.SMD_STUDIO = true" in html
    assert "window.SMD_STUDIO_SCHEMA = null" in html


@pytest.mark.asyncio
async def test_schema_studio_existing_schema(async_client):
    await _register(async_client)
    created = await _create(async_client, name="Studio")

    resp = await async_client.get(f"/ui/schemas/{created['id']}")
    assert resp.status_code == 200
    html = resp.text
    assert 'id="studio-topbar"' in html
    assert "Studio" in html
    assert created["id"] in html
    assert "window.SMD_STUDIO = true" in html
    assert '"can_edit": true' in html


@pytest.mark.asyncio
async def test_schema_studio_rejects_foreign_private_schema(async_client):
    owner = await async_client.post(
        "/auth/register",
        json={"email": "studio-owner@example.com", "password": "password123"},
    )
    owner_headers = {"Authorization": f"Bearer {owner.json()['token']}"}
    created = await async_client.post(
        "/api/schemas",
        json={"name": "Private", "pydantic_schema": VALID_CODE},
        headers=owner_headers,
    )
    other = await async_client.post(
        "/auth/register",
        json={"email": "studio-other@example.com", "password": "password123"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['token']}"}
    resp = await async_client.get(
        f"/ui/schemas/{created.json()['id']}", headers=other_headers
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_schema_studio_shared_is_read_only(async_client):
    owner = await async_client.post(
        "/auth/register",
        json={"email": "studio-shared-owner@example.com", "password": "password123"},
    )
    owner_headers = {"Authorization": f"Bearer {owner.json()['token']}"}
    created = await async_client.post(
        "/api/schemas",
        json={"name": "Shared Studio", "pydantic_schema": VALID_CODE},
        headers=owner_headers,
    )
    schema_id = created.json()["id"]
    await async_client.put(
        f"/api/schemas/{schema_id}",
        json={"is_public": True},
        headers=owner_headers,
    )

    other = await async_client.post(
        "/auth/register",
        json={"email": "studio-shared-other@example.com", "password": "password123"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['token']}"}
    resp = await async_client.get(f"/ui/schemas/{schema_id}", headers=other_headers)
    assert resp.status_code == 200
    assert '"can_edit": false' in resp.text


@pytest.mark.asyncio
async def test_schema_library_page_for_regular_users(async_client):
    await _register(async_client)
    resp = await async_client.get("/ui/schemas")
    assert resp.status_code == 200
    html = resp.text
    assert 'id="schema-library"' in html
    assert 'id="schema-search"' in html
    assert 'id="schema-tabs"' in html
    assert "/api/schemas" in html
    assert "/api/schemas/shared" in html
    assert "data-i18n=\"My schemas\"" in html
    assert "data-i18n=\"New schema\"" in html
