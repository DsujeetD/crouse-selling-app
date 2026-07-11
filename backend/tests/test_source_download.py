import io
import os
import zipfile
from pathlib import PurePosixPath

import pytest
import requests


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    raise RuntimeError("REACT_APP_BACKEND_URL is required for backend tests")
BASE_URL = BASE_URL.rstrip("/")


@pytest.fixture
def api_client():
    # Shared HTTP client for source download endpoint checks
    session = requests.Session()
    return session


def _zip_names(content: bytes):
    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
        return zf.namelist()


def _contains_path_parts(path: str, banned_parts: set[str]) -> bool:
    parts = set(PurePosixPath(path).parts)
    return any(part in parts for part in banned_parts)


def test_download_source_status_and_headers(api_client):
    # Download source archive status and response header contract
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200
    assert "application/zip" in response.headers.get("content-type", "")
    assert response.headers.get("content-disposition") == 'attachment; filename="forge-ai-builder-source.zip"'


def test_download_source_zip_opens_and_contains_backend_frontend(api_client):
    # Archive opens and includes backend/frontend source trees
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200

    names = _zip_names(response.content)
    assert len(names) > 0
    assert any(name.startswith("forge-ai-builder/backend/") for name in names)
    assert any(name.startswith("forge-ai-builder/frontend/") for name in names)


def test_download_source_excludes_secret_and_heavy_paths(api_client):
    # Sensitive files and heavy folders are excluded from archive
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200

    names = _zip_names(response.content)
    names_set = set(names)

    assert "forge-ai-builder/backend/.env" not in names_set
    assert "forge-ai-builder/frontend/.env" not in names_set

    banned_parts = {
        "node_modules",
        "build",
        "dist",
        "__pycache__",
        ".git",
        ".pytest_cache",
        ".yarn",
        "coverage",
    }
    offenders = [name for name in names if _contains_path_parts(name, banned_parts)]
    assert offenders == []


def test_download_source_contains_env_examples(api_client):
    # Archive includes consumable environment templates
    response = api_client.get(f"{BASE_URL}/api/download-source", timeout=60)
    assert response.status_code == 200

    names = set(_zip_names(response.content))
    assert "forge-ai-builder/backend/.env.example" in names
    assert "forge-ai-builder/frontend/.env.example" in names
