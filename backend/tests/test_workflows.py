import pytest

@pytest.mark.asyncio
async def test_create_workflow(client):
    r = await client.post("/workflows", json={"name": "Test Flow"})
    assert r.status_code == 201
    assert r.json()["name"] == "Test Flow"

@pytest.mark.asyncio
async def test_list_workflows(client):
    r = await client.get("/workflows")
    assert r.status_code == 200
    assert isinstance(r.json(), list)