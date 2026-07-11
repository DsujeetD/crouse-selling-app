import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from auth_routes import router as auth_router
from database import client
from project_routes import router as project_router
from source_download import router as source_download_router

app = FastAPI(title="Forge AI Builder", version="1.0.0")

@app.get("/api/health")
async def health():
    return {"status": "ready", "service": "forge-ai"}

app.include_router(auth_router)
app.include_router(project_router)
app.include_router(source_download_router)

origins = os.environ["CORS_ORIGINS"].split(",")
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[] if "*" in origins else origins,
    allow_origin_regex=".*" if "*" in origins else None,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()