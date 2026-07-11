import json
import os
import re
import uuid
import asyncio
from datetime import datetime, timezone

from emergentintegrations.llm.chat import LlmChat, StreamDone, TextDelta, UserMessage
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from auth_routes import current_user
from database import db
from local_generator import build_local_project
from models import GenerateInput, Project, ProjectCreate, PublicProject

router = APIRouter(prefix="/api", tags=["projects"])

SYSTEM_PROMPT = """You are Forge, an elite autonomous product engineer and visual designer. Build a complete, polished, responsive website from the user's request. Return ONLY valid JSON, no markdown fences, using this exact shape: {"name":"Short product name","summary":"One sentence","preview_html":"A complete self-contained HTML document with embedded CSS and JavaScript","files":{"index.html":"same complete HTML","README.md":"clear project notes","src/App.jsx":"representative React source","src/styles.css":"representative styles"}}. The preview must work inside an iframe without a build step. Use rich real content, responsive layouts, accessible controls, meaningful interactions, no placeholder lorem ipsum, and no external APIs requiring secrets. Avoid generic purple gradients. Keep the JSON response under 45000 characters and correctly escape strings."""


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def parse_generation(raw: str) -> dict:
    cleaned = raw.strip().replace("```json", "").replace("```", "").strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise ValueError("The AI did not return a complete project")
        data = json.loads(match.group(0))
    if not isinstance(data.get("files"), dict) or not data.get("preview_html"):
        raise ValueError("The generated project is missing required files")
    return data


async def owned_project(project_id: str, user_id: str) -> dict:
    project = await db.projects.find_one({"project_id": project_id, "user_id": user_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def with_messages(project: dict) -> Project:
    messages = await db.chat_messages.find({"project_id": project["project_id"]}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return Project(**{**project, "messages": messages})


@router.post("/projects", response_model=Project)
async def create_project(payload: ProjectCreate, request: Request):
    user = await current_user(request)
    timestamp = now_iso()
    project = {
        "project_id": f"proj_{uuid.uuid4().hex[:12]}", "user_id": user["user_id"],
        "name": "Untitled build", "description": payload.prompt[:140],
        "initial_prompt": payload.prompt, "project_type": payload.project_type,
        "status": "draft", "files": {}, "preview_html": "", "published_slug": None,
        "created_at": timestamp, "updated_at": timestamp,
    }
    await db.projects.insert_one(project.copy())
    return Project(**project)


@router.get("/projects", response_model=list[Project])
async def list_projects(request: Request):
    user = await current_user(request)
    projects = await db.projects.find({"user_id": user["user_id"]}, {"_id": 0}).sort("updated_at", -1).to_list(100)
    return [Project(**project) for project in projects]


@router.get("/projects/{project_id}", response_model=Project)
async def get_project(project_id: str, request: Request):
    user = await current_user(request)
    return await with_messages(await owned_project(project_id, user["user_id"]))


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str, request: Request):
    user = await current_user(request)
    await owned_project(project_id, user["user_id"])
    await db.projects.delete_one({"project_id": project_id, "user_id": user["user_id"]})
    await db.chat_messages.delete_many({"project_id": project_id})
    return {"message": "Project deleted"}


@router.post("/projects/{project_id}/generate")
async def generate_project(project_id: str, payload: GenerateInput, request: Request):
    user = await current_user(request)
    project = await owned_project(project_id, user["user_id"])
    message_id = f"msg_{uuid.uuid4().hex[:12]}"
    await db.chat_messages.insert_one({
        "message_id": message_id, "project_id": project_id, "role": "user",
        "content": payload.prompt, "created_at": now_iso(),
    })
    await db.projects.update_one({"project_id": project_id}, {"$set": {"status": "generating", "updated_at": now_iso()}})

    async def events():
        def emit(kind, data):
            return f"event: {kind}\ndata: {json.dumps(data)}\n\n"
        yield emit("status", {"message": "Understanding your idea", "progress": 8})
        context = ""
        if project.get("files"):
            context = f"\nExisting project files to improve:\n{json.dumps(project['files'])[:26000]}"
        request_text = f"User request: {payload.prompt}\nProject type: {project['project_type']}{context}"
        if not os.environ.get("EMERGENT_LLM_KEY"):
            yield emit("status", {"message": "Building locally on your computer", "progress": 45})
            await asyncio.sleep(0.2)
            generated = build_local_project(payload.prompt)
            updated = {
                "name": generated["name"][:80], "description": generated["summary"][:240],
                "preview_html": generated["preview_html"], "files": generated["files"],
                "status": "ready", "updated_at": now_iso(),
            }
            await db.projects.update_one({"project_id": project_id}, {"$set": updated})
            assistant_text = f"Built **{updated['name']}** locally — no external AI connection was used."
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "project_id": project_id,
                "role": "assistant", "content": assistant_text, "created_at": now_iso(),
            })
            yield emit("complete", {"project": {**project, **updated}, "message": assistant_text, "progress": 100})
            return
        chat = LlmChat(
            api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"forge-{project_id}-{uuid.uuid4().hex[:6]}",
            system_message=SYSTEM_PROMPT,
        ).with_model("openai", "gpt-5.2")
        chunks, count = [], 0
        try:
            async with asyncio.timeout(25):
                async for event in chat.stream_message(UserMessage(text=request_text)):
                    if isinstance(event, TextDelta):
                        chunks.append(event.content)
                        count += 1
                        if count % 18 == 0:
                            yield emit("status", {"message": "Crafting interface and interactions", "progress": min(82, 18 + count // 3)})
                    elif isinstance(event, StreamDone):
                        break
            generated = parse_generation("".join(chunks))
            updated = {
                "name": generated.get("name", project["name"])[:80],
                "description": generated.get("summary", payload.prompt[:140])[:240],
                "preview_html": generated["preview_html"], "files": generated["files"],
                "status": "ready", "updated_at": now_iso(),
            }
            await db.projects.update_one({"project_id": project_id}, {"$set": updated})
            assistant_text = f"Built **{updated['name']}** — {updated['description']}"
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "project_id": project_id,
                "role": "assistant", "content": assistant_text, "created_at": now_iso(),
            })
            yield emit("complete", {"project": {**project, **updated}, "message": assistant_text, "progress": 100})
        except Exception as exc:
            generated = build_local_project(payload.prompt)
            updated = {
                "name": generated["name"][:80], "description": generated["summary"][:240],
                "preview_html": generated["preview_html"], "files": generated["files"],
                "status": "ready", "updated_at": now_iso(),
            }
            await db.projects.update_one({"project_id": project_id}, {"$set": updated})
            assistant_text = "The cloud builder was unavailable, so I completed this build locally with a working preview."
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "project_id": project_id,
                "role": "assistant", "content": assistant_text, "created_at": now_iso(),
            })
            yield emit("complete", {"project": {**project, **updated}, "message": assistant_text, "progress": 100, "fallback": True})

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/projects/{project_id}/publish", response_model=Project)
async def publish_project(project_id: str, request: Request):
    user = await current_user(request)
    project = await owned_project(project_id, user["user_id"])
    if not project.get("preview_html"):
        raise HTTPException(status_code=400, detail="Generate the project before publishing")
    slug = project.get("published_slug") or f"{re.sub(r'[^a-z0-9]+', '-', project['name'].lower()).strip('-')[:36]}-{uuid.uuid4().hex[:6]}"
    await db.projects.update_one({"project_id": project_id}, {"$set": {"published_slug": slug, "updated_at": now_iso()}})
    project.update({"published_slug": slug, "updated_at": now_iso()})
    return await with_messages(project)


@router.get("/published/{slug}", response_model=PublicProject)
async def public_project(slug: str):
    project = await db.projects.find_one({"published_slug": slug}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Published project not found")
    return PublicProject(**project)