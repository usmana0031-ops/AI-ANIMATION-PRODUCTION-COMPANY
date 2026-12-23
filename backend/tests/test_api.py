import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client

def test_health_and_readiness(client):
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/ready").status_code == 200

def test_projects_require_auth(client):
    assert client.get("/api/v1/projects").status_code == 401

def test_phase1_user_project_episode_asset_settings_and_logout(client):
    email = f"{uuid.uuid4().hex}@example.com"
    payload = {"email": email, "full_name": "Phase One Test", "password": "test-password-123"}
    registered = client.post("/api/v1/auth/register", json=payload)
    assert registered.status_code == 201, registered.text
    token = registered.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    created = client.post("/api/v1/projects", headers=headers, json={"name": "Test Series"})
    assert created.status_code == 201
    project_id = created.json()["id"]
    assert client.get(f"/api/v1/projects/{project_id}", headers=headers).status_code == 200
    updated_project = client.patch(f"/api/v1/projects/{project_id}", headers=headers, json={"status": "in_production"})
    assert updated_project.status_code == 200
    assert updated_project.json()["status"] == "in_production"
    assert len(client.get("/api/v1/projects?q=Test", headers=headers).json()) == 1

    episode = client.post(f"/api/v1/projects/{project_id}/episodes", headers=headers, json={"episode_number": 1, "title": "The Beginning"})
    assert episode.status_code == 201
    duplicate = client.post(f"/api/v1/projects/{project_id}/episodes", headers=headers, json={"episode_number": 1, "title": "Duplicate"})
    assert duplicate.status_code == 409
    assert len(client.get(f"/api/v1/projects/{project_id}/episodes", headers=headers).json()) == 1

    uploaded = client.post(f"/api/v1/projects/{project_id}/assets", headers=headers, files={"file": ("sample.glb", b"glTF" + (2).to_bytes(4, "little") + (12).to_bytes(4, "little"), "model/gltf-binary")})
    assert uploaded.status_code == 201
    asset_id = uploaded.json()["id"]
    assert len(client.get(f"/api/v1/projects/{project_id}/assets", headers=headers).json()) == 1
    global_assets = client.get("/api/v1/assets", headers=headers)
    assert global_assets.status_code == 200 and global_assets.json()[0]["project_name"] == "Test Series"
    assert client.get(f"/api/v1/assets/{asset_id}/download", headers=headers).status_code == 200
    assert client.delete(f"/api/v1/assets/{asset_id}", headers=headers).status_code == 204

    settings = client.patch("/api/v1/settings", headers=headers, json={"theme_preference": "dark", "default_pipeline": "hybrid"})
    assert settings.status_code == 200
    assert settings.json()["default_pipeline"] == "hybrid"
    assert client.get("/api/v1/activity", headers=headers).status_code == 200

    login = client.post("/api/v1/auth/login", json={"email": email, "password": payload["password"]})
    assert login.status_code == 200
    assert client.delete(f"/api/v1/projects/{project_id}", headers=headers).status_code == 204
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_cross_user_project_isolation_and_bad_upload_rejection(client):
    def register_user():
        email = f"{uuid.uuid4().hex}@example.com"
        response = client.post("/api/v1/auth/register", json={"email": email, "full_name": "Isolation Test", "password": "test-password-123"})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
    owner_headers = register_user()
    other_headers = register_user()
    project = client.post("/api/v1/projects", headers=owner_headers, json={"name": "Private Project"}).json()
    assert client.get(f"/api/v1/projects/{project['id']}", headers=other_headers).status_code == 404
    invalid = client.post(f"/api/v1/projects/{project['id']}/assets", headers=owner_headers, files={"file": ("broken.glb", b"not-a-glb", "model/gltf-binary")})
    assert invalid.status_code == 415
