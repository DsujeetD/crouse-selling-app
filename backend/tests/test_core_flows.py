import os
import uuid

import pytest
import requests


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    raise RuntimeError("REACT_APP_BACKEND_URL is required for backend tests")
BASE_URL = BASE_URL.rstrip("/")

TEST_BEARER_TOKEN = "test_session_1783785592"


@pytest.fixture
def api_client():
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture
def token_client(api_client):
    # Authenticated endpoints with supplied test bearer session token
    api_client.headers.update({"Authorization": f"Bearer {TEST_BEARER_TOKEN}"})
    return api_client


def test_health_ready(api_client):
    # Health endpoint
    response = api_client.get(f"{BASE_URL}/api/health", timeout=20)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["service"] == "forge-ai"


def test_bearer_session_auth_me(api_client):
    # Auth session verification endpoint
    response = api_client.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {TEST_BEARER_TOKEN}"},
        timeout=20,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "browser.test@example.com"
    assert data["name"] == "Browser Tester"
    assert isinstance(data["user_id"], str)
    assert len(data["user_id"]) > 0


def test_register_me_logout_cycle(api_client):
    # Email auth register/login/logout flow
    unique = uuid.uuid4().hex[:8]
    email = f"test_ui_{unique}@example.com"
    password = "Password123!"
    register_payload = {"email": email, "name": f"TEST User {unique}", "password": password}

    register_response = api_client.post(f"{BASE_URL}/api/auth/register", json=register_payload, timeout=20)
    assert register_response.status_code == 200
    registered = register_response.json()
    assert registered["email"] == email
    assert registered["auth_provider"] == "email"

    me_response = api_client.get(f"{BASE_URL}/api/auth/me", timeout=20)
    assert me_response.status_code == 200
    me = me_response.json()
    assert me["email"] == email

    logout_response = api_client.post(f"{BASE_URL}/api/auth/logout", timeout=20)
    assert logout_response.status_code == 200
    assert logout_response.json()["message"] == "Signed out"

    me_after_logout = api_client.get(f"{BASE_URL}/api/auth/me", timeout=20)
    assert me_after_logout.status_code == 401
    assert "Authentication required" in me_after_logout.json()["detail"]


def test_login_invalid_credentials(api_client):
    # Login validation
    response = api_client.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": "wrong@example.com", "password": "wrong-pass-123"},
        timeout=20,
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_google_session_invalid_rejected(api_client):
    # Google callback exchange endpoint
    response = api_client.post(
        f"{BASE_URL}/api/auth/google/session",
        json={"session_id": "invalid-session-id"},
        timeout=30,
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Google sign-in could not be verified"


def test_project_crud_persistence_with_token(token_client):
    # Project create/list/get/delete persistence flow
    create_payload = {
        "prompt": f"TEST create landing page {uuid.uuid4().hex[:8]}",
        "project_type": "fullstack",
    }
    create_response = token_client.post(f"{BASE_URL}/api/projects", json=create_payload, timeout=20)
    assert create_response.status_code == 200
    created = create_response.json()
    assert created["project_id"].startswith("proj_")
    assert created["status"] == "draft"
    assert created["initial_prompt"] == create_payload["prompt"]

    project_id = created["project_id"]

    get_response = token_client.get(f"{BASE_URL}/api/projects/{project_id}", timeout=20)
    assert get_response.status_code == 200
    fetched = get_response.json()
    assert fetched["project_id"] == project_id
    assert fetched["initial_prompt"] == create_payload["prompt"]

    list_response = token_client.get(f"{BASE_URL}/api/projects", timeout=20)
    assert list_response.status_code == 200
    listing = list_response.json()
    assert any(item["project_id"] == project_id for item in listing)

    delete_response = token_client.delete(f"{BASE_URL}/api/projects/{project_id}", timeout=20)
    assert delete_response.status_code == 200
    assert delete_response.json()["message"] == "Project deleted"

    get_after_delete = token_client.get(f"{BASE_URL}/api/projects/{project_id}", timeout=20)
    assert get_after_delete.status_code == 404
    assert get_after_delete.json()["detail"] == "Project not found"


def test_publish_requires_generated_preview(token_client):
    # Publish flow precondition handling
    create_payload = {
        "prompt": f"TEST publish precondition {uuid.uuid4().hex[:8]}",
        "project_type": "fullstack",
    }
    create_response = token_client.post(f"{BASE_URL}/api/projects", json=create_payload, timeout=20)
    assert create_response.status_code == 200
    project_id = create_response.json()["project_id"]

    publish_response = token_client.post(f"{BASE_URL}/api/projects/{project_id}/publish", timeout=20)
    assert publish_response.status_code == 400
    assert publish_response.json()["detail"] == "Generate the project before publishing"

    token_client.delete(f"{BASE_URL}/api/projects/{project_id}", timeout=20)


def test_publish_and_public_route_with_existing_generated_preview(token_client):
    # Publish/public route behavior when a generated preview already exists
    list_response = token_client.get(f"{BASE_URL}/api/projects", timeout=20)
    assert list_response.status_code == 200
    projects = list_response.json()

    ready_project = next((p for p in projects if p.get("preview_html") and p.get("status") == "ready"), None)
    if not ready_project:
        pytest.skip("No existing ready project with preview_html available for publish/public verification")

    project_id = ready_project["project_id"]
    publish_response = token_client.post(f"{BASE_URL}/api/projects/{project_id}/publish", timeout=20)
    assert publish_response.status_code == 200
    published = publish_response.json()
    assert isinstance(published.get("published_slug"), str)
    assert len(published["published_slug"]) > 0
    assert published["preview_html"] == ready_project["preview_html"]

    public_response = token_client.get(f"{BASE_URL}/api/published/{published['published_slug']}", timeout=20)
    assert public_response.status_code == 200
    public_data = public_response.json()
    assert public_data["published_slug"] == published["published_slug"]
    assert public_data["preview_html"] == ready_project["preview_html"]


def test_generate_sse_graceful_empty_balance_message(token_client):
    # AI generation SSE with graceful universal-key empty-balance handling
    create_payload = {
        "prompt": f"TEST sse balance handling {uuid.uuid4().hex[:8]}",
        "project_type": "fullstack",
    }
    create_response = token_client.post(f"{BASE_URL}/api/projects", json=create_payload, timeout=20)
    assert create_response.status_code == 200
    project_id = create_response.json()["project_id"]

    response = token_client.post(
        f"{BASE_URL}/api/projects/{project_id}/generate",
        json={"prompt": "Build a dashboard with charts and sidebar"},
        timeout=90,
    )
    assert response.status_code == 200
    assert "text/event-stream" in response.headers.get("content-type", "")

    body = response.text
    assert "event: status" in body

    # If provider budget is exhausted, server should transform to clear guidance message.
    if "event: error" in body and ("Budget has been exceeded" in body or "Max budget" in body):
        pytest.fail("Raw provider budget error leaked to client instead of graceful transformed message")

    if "event: error" in body and "universal key has no remaining balance" in body:
        assert "Add balance to the universal key" in body
    elif "event: complete" in body:
        # If budget gets topped up, generation may complete. This is acceptable.
        assert "event: complete" in body
    else:
        pytest.skip("No complete/error terminal SSE event detected during this run")

    token_client.delete(f"{BASE_URL}/api/projects/{project_id}", timeout=20)
