import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_and_readiness():
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/ready").status_code == 200

def test_projects_require_auth():
    assert client.get("/api/v1/projects").status_code == 401

def test_register_login_and_project_crud_foundation():
    email = f"{uuid.uuid4().hex}@example.test"
    payload = {"email": email, "full_name": "Phase One Test", "password": "test-password-123"}
    registered = client.post("/api/v1/auth/register", json=payload)
    assert registered.status_code == 201
    token = registered.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    created = client.post("/api/v1/projects", headers=headers, json={"name": "Test Series"})
    assert created.status_code == 201
    project_id = created.json()["id"]
    assert client.get(f"/api/v1/projects/{project_id}", headers=headers).status_code == 200
    login = client.post("/api/v1/auth/login", json={"email": email, "password": payload["password"]})
    assert login.status_code == 200
    assert client.delete(f"/api/v1/projects/{project_id}", headers=headers).status_code == 204
