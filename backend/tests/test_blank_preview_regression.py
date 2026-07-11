import io
import json
import os
import time
import zipfile
from pathlib import Path
import sys

import pytest
import requests

sys.path.append(str(Path(__file__).resolve().parents[1]))
from local_generator import build_local_project


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    raise RuntimeError("REACT_APP_BACKEND_URL is required for backend tests")
BASE_URL = BASE_URL.rstrip("/")

TEST_BEARER_TOKEN = "test_session_1783785592"
APP_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def api_client():
    """Shared HTTP client for regression checks around blank-preview/source-download issues."""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture
def token_client(api_client):
    """Authenticated HTTP client for protected project APIs."""
    api_client.headers.update({"Authorization": f"Bearer {TEST_BEARER_TOKEN}"})
    return api_client


def _zip_names(content: bytes) -> list[str]:
    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
        return zf.namelist()


def _zip_read_text(content: bytes, member: str) -> str:
    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
        return zf.read(member).decode("utf-8", errors="ignore")


def test_local_generator_preview_is_nonblank_and_offline_safe():
    # local_generator contract: nonblank complete preview with no external asset references
    generated = build_local_project("Create a polished local analytics page with CTA")
    preview = generated["preview_html"]

    assert isinstance(preview, str)
    assert len(preview.strip()) > 1000
    lower = preview.lower()
    assert "<!doctype html>" in lower
    assert "<html" in lower
    assert "<body" in lower
    assert "http://" not in lower
    assert "https://" not in lower


def test_generate_sse_emits_complete_with_ready_project_files_and_preview(token_client):
    # generation stream must terminate with complete event and ready + files + preview_html payload
    create = token_client.post(
        f"{BASE_URL}/api/projects",
        json={"prompt": "TEST regression builder", "project_type": "fullstack"},
        timeout=20,
    )
    assert create.status_code == 200
    project_id = create.json()["project_id"]

    started = time.monotonic()
    response = token_client.post(
        f"{BASE_URL}/api/projects/{project_id}/generate",
        json={"prompt": "Build a modern B2B SaaS landing page with pricing and FAQ"},
        stream=True,
        timeout=60,
    )
    assert response.status_code == 200
    assert "text/event-stream" in response.headers.get("content-type", "")

    terminal_complete = None
    event_type = ""
    for raw in response.iter_lines(decode_unicode=True):
        if not raw:
            continue
        if raw.startswith("event: "):
            event_type = raw.split("event: ", 1)[1].strip()
            continue
        if raw.startswith("data: "):
            payload = json.loads(raw.split("data: ", 1)[1])
            if event_type == "complete":
                terminal_complete = payload
                break

    elapsed = time.monotonic() - started
    assert terminal_complete is not None
    project = terminal_complete["project"]
    assert project["status"] == "ready"
    assert isinstance(project.get("files"), dict)
    assert len(project["files"]) > 0
    assert isinstance(project.get("preview_html"), str)
    assert len(project["preview_html"].strip()) > 200
    assert "<html" in project["preview_html"].lower()
    assert elapsed <= 60

    token_client.delete(f"{BASE_URL}/api/projects/{project_id}", timeout=20)


def test_cloud_timeout_fallback_contract_is_guarded_and_terminal_complete():
    # code-level regression contract for timeout fallback to local generation
    code = (APP_ROOT / "backend" / "project_routes.py").read_text(encoding="utf-8")
    assert "async with asyncio.timeout(25):" in code
    assert "except Exception as exc:" in code
    assert "generated = build_local_project(payload.prompt)" in code
    assert '"status": "ready"' in code
    assert 'yield emit("complete", {"project": {**project, **updated}, "message": assistant_text, "progress": 100, "fallback": True})' in code


def test_download_source_zip_contains_required_files_and_env_contracts(api_client):
    # source archive contract: required files included, real .env excluded, examples included
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200
    names = set(_zip_names(response.content))

    required = {
        "forge-ai-builder/backend/local_generator.py",
        "forge-ai-builder/backend/project_routes.py",
        "forge-ai-builder/start.sh",
        "forge-ai-builder/docker-compose.yml",
        "forge-ai-builder/LOCAL_SETUP.md",
        "forge-ai-builder/backend/.env.example",
        "forge-ai-builder/frontend/.env.example",
    }
    assert required.issubset(names)
    assert "forge-ai-builder/backend/.env" not in names
    assert "forge-ai-builder/frontend/.env" not in names


def test_download_source_zip_contains_latest_timeout_fallback_logic(api_client):
    # downloaded project_routes.py should carry timeout+fallback logic that prevents blank preview stalls
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200

    project_routes = _zip_read_text(response.content, "forge-ai-builder/backend/project_routes.py")
    assert "async with asyncio.timeout(25):" in project_routes
    assert "generated = build_local_project(payload.prompt)" in project_routes
    assert 'yield emit("complete", {"project": {**project, **updated}, "message": assistant_text, "progress": 100, "fallback": True})' in project_routes
