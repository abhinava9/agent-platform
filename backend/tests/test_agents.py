import pytest

@pytest.mark.asyncio
async def test_create_agent(client):
    r = await client.post("/agents", json={
        "name": "Test Agent", "role": "tester",
        "system_prompt": "You are a test agent.", "model": "gpt-4o-mini", "provider": "openai"
    })
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Test Agent"
    assert data["id"]

@pytest.mark.asyncio
async def test_list_agents(client):
    r = await client.get("/agents")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

@pytest.mark.asyncio
async def test_get_agent(client):
    create = await client.post("/agents", json={
        "name": "Fetch Me", "role": "fetcher", "system_prompt": "test", "model": "gpt-4o-mini"
    })
    agent_id = create.json()["id"]
    r = await client.get(f"/agents/{agent_id}")
    assert r.status_code == 200
    assert r.json()["id"] == agent_id

@pytest.mark.asyncio
async def test_update_agent(client):
    create = await client.post("/agents", json={
        "name": "Old Name", "role": "updater", "system_prompt": "test", "model": "gpt-4o-mini"
    })
    agent_id = create.json()["id"]
    r = await client.put(f"/agents/{agent_id}", json={"name": "New Name"})
    assert r.status_code == 200
    assert r.json()["name"] == "New Name"

@pytest.mark.asyncio
async def test_delete_agent(client):
    create = await client.post("/agents", json={
        "name": "Delete Me", "role": "deletable", "system_prompt": "test", "model": "gpt-4o-mini"
    })
    agent_id = create.json()["id"]
    r = await client.delete(f"/agents/{agent_id}")
    assert r.status_code == 204