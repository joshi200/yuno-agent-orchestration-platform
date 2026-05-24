from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get('/health')
    assert r.status_code == 200
    assert r.json()['status'] == 'ok'

def test_agents_list_seeded():
    r = client.get('/api/agents')
    assert r.status_code == 200
    assert len(r.json()) >= 4

def test_agent_crud():
    payload = {"name":"TestAgent","role":"Test Role","system_prompt":"test","tools":["unit_test"],"channels":["internal"]}
    r = client.post('/api/agents', json=payload)
    assert r.status_code in (200, 400)
    agents = client.get('/api/agents').json()
    agent = next(a for a in agents if a['name'] == 'TestAgent')
    r = client.put(f"/api/agents/{agent['id']}", json={"role":"Updated Role"})
    assert r.status_code == 200
    assert r.json()['role'] == 'Updated Role'
    r = client.delete(f"/api/agents/{agent['id']}")
    assert r.status_code == 200

def test_workflow_creation():
    r = client.post('/api/workflows/run', json={"template_key":"content_governance","input_text":"Review a fintech AI strategy page"})
    assert r.status_code == 200
    assert r.json()['status'] == 'queued'
