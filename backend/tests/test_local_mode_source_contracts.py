import io
import os
import re
import sys
import zipfile
from pathlib import Path

import pytest
import requests

sys.path.append(str(Path(__file__).resolve().parents[1]))
from local_generator import build_local_project


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    raise RuntimeError("REACT_APP_BACKEND_URL is required for backend tests")
BASE_URL = BASE_URL.rstrip("/")

APP_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def api_client():
    # Shared HTTP client for source ZIP endpoint checks
    return requests.Session()


def _zip_file_map(content: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def _zip_names(content: bytes) -> list[str]:
    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
        return zf.namelist()


def test_download_source_has_required_artifacts(api_client):
    # Source archive should include full-stack launcher and required local-mode files
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200

    names = set(_zip_names(response.content))
    required = {
        "forge-ai-builder/start.sh",
        "forge-ai-builder/docker-compose.yml",
        "forge-ai-builder/LOCAL_SETUP.md",
        "forge-ai-builder/backend/Dockerfile",
        "forge-ai-builder/frontend/Dockerfile",
        "forge-ai-builder/backend/local_generator.py",
    }
    missing = [path for path in required if path not in names]
    assert missing == []
    assert len(names) >= 80


def test_download_source_contains_referenced_fullstack_source_files(api_client):
    # ZIP should include representative frontend/backend source files for full-stack handoff
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200
    names = set(_zip_names(response.content))
    expected = {
        "forge-ai-builder/backend/project_routes.py",
        "forge-ai-builder/backend/source_download.py",
        "forge-ai-builder/backend/auth_routes.py",
        "forge-ai-builder/frontend/src/pages/BuilderPage.jsx",
        "forge-ai-builder/frontend/src/pages/LoginPage.jsx",
    }
    missing = [path for path in expected if path not in names]
    assert missing == []


def test_download_source_excludes_real_env_files_and_secret_patterns(api_client):
    # Archive must not ship real env files or leaked provider keys
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200

    file_map = _zip_file_map(response.content)
    names = set(file_map.keys())

    assert "forge-ai-builder/backend/.env" not in names
    assert "forge-ai-builder/frontend/.env" not in names
    assert all(not path.endswith("/.env") for path in names)

    combined_text = "\n".join(
        payload.decode("utf-8", errors="ignore")
        for path, payload in file_map.items()
        if not path.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico"))
    )
    assert re.search(r"sk-emergent-[A-Za-z0-9]+", combined_text) is None


def test_docker_compose_local_mode_contract():
    # Local compose contract: mongo+backend+frontend + local mode + empty key allowed + HTTP cookie
    compose = (APP_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "mongo:" in compose
    assert "backend:" in compose
    assert "frontend:" in compose
    assert "REACT_APP_LOCAL_MODE: \"true\"" in compose
    assert "EMERGENT_LLM_KEY: ${EMERGENT_LLM_KEY:-}" in compose
    assert "COOKIE_SECURE: \"false\"" in compose


def test_local_setup_instructions_for_react_shell_and_startup():
    # Downloaded instructions should explain why direct React HTML open is blank and provide one-command start
    setup = (APP_ROOT / "LOCAL_SETUP.md").read_text(encoding="utf-8")
    assert "Opening `frontend/public/index.html` directly shows a blank shell" in setup
    assert "bash start.sh" in setup
    assert "http://localhost:3000" in setup


def test_start_script_uses_one_command_docker_compose_launcher():
    # One-command launcher script should run compose up --build
    launcher = (APP_ROOT / "start.sh").read_text(encoding="utf-8")
    assert "docker compose up --build" in launcher


def test_local_generator_produces_nonblank_complete_preview_html():
    # Keyless generator output should be complete and nonblank
    generated = build_local_project("Build a modern analytics dashboard for sales teams")
    preview = generated["preview_html"]

    assert isinstance(preview, str)
    assert len(preview) > 1200
    assert "<!doctype html>" in preview.lower()
    assert "<html" in preview.lower()
    assert "<body" in preview.lower()
    assert "<script>" in preview.lower()


def test_local_generator_preview_is_self_contained_without_external_http_assets():
    # Preview should be self-contained for offline/local usage
    generated = build_local_project("Create a product landing page for local demo")
    preview = generated["preview_html"].lower()
    assert "http://" not in preview
    assert "https://" not in preview


def test_local_generator_files_and_preview_match_index_html():
    # Generated file persistence contract: index.html and preview_html should be identical
    generated = build_local_project("Create a portfolio website for a photographer")
    files = generated["files"]
    assert "index.html" in files
    assert files["index.html"] == generated["preview_html"]


def test_keyless_generate_branch_contract_emits_complete_event_path():
    # SSE keyless branch should mark ready state and emit complete event
    project_routes = (APP_ROOT / "backend" / "project_routes.py").read_text(encoding="utf-8")
    assert 'if not os.environ.get("EMERGENT_LLM_KEY")' in project_routes
    assert '"status": "ready"' in project_routes
    assert '"preview_html": generated["preview_html"]' in project_routes
    assert '"files": generated["files"]' in project_routes
    assert 'yield emit("complete"' in project_routes


def test_auth_cookie_secure_contract_for_local_http_mode():
    # Local HTTP mode should set secure cookie off through env and auth route wiring
    compose = (APP_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    auth_routes = (APP_ROOT / "backend" / "auth_routes.py").read_text(encoding="utf-8")
    assert 'COOKIE_SECURE: "false"' in compose
    assert 'COOKIE_SECURE = os.environ["COOKIE_SECURE"].lower() == "true"' in auth_routes
    assert 'secure=COOKIE_SECURE' in auth_routes
    assert 'samesite="none" if COOKIE_SECURE else "lax"' in auth_routes
