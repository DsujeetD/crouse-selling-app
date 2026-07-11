import io
import os
import zipfile
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api", tags=["source"])
APP_ROOT = Path(__file__).resolve().parent.parent
INCLUDED_ROOTS = ("backend", "frontend")
ROOT_FILES = ("docker-compose.yml", "start.sh", "LOCAL_SETUP.md")
EXCLUDED_PARTS = {
    ".git", ".env", "node_modules", "build", "dist", "__pycache__",
    ".pytest_cache", ".yarn", "coverage", "test_reports",
}


def include_file(path: Path) -> bool:
    relative = path.relative_to(APP_ROOT)
    return not any(part in EXCLUDED_PARTS or part.endswith(".pyc") for part in relative.parts)


@router.get("/download-source")
async def download_source():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for root_name in INCLUDED_ROOTS:
            root = APP_ROOT / root_name
            for current, directories, filenames in os.walk(root):
                directories[:] = [name for name in directories if name not in EXCLUDED_PARTS]
                for filename in filenames:
                    path = Path(current) / filename
                    if include_file(path):
                        bundle.write(path, Path("forge-ai-builder") / path.relative_to(APP_ROOT))
        for filename in ROOT_FILES:
            path = APP_ROOT / filename
            if path.is_file():
                bundle.write(path, Path("forge-ai-builder") / filename)
        bundle.writestr(
            "forge-ai-builder/backend/.env.example",
            'MONGO_URL="mongodb://localhost:27017"\nDB_NAME="forge_ai"\nCORS_ORIGINS="http://localhost:3000"\nEMERGENT_LLM_KEY="your-key"\nJWT_SECRET="change-me"\nCOOKIE_SECURE="false"\n',
        )
        bundle.writestr(
            "forge-ai-builder/frontend/.env.example",
            "REACT_APP_BACKEND_URL=http://localhost:8001\nREACT_APP_LOCAL_MODE=true\n",
        )
    archive.seek(0)
    return StreamingResponse(
        archive,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="forge-ai-builder-source.zip"'},
    )