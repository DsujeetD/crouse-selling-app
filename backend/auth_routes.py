import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import requests
from fastapi import APIRouter, HTTPException, Request, Response

from database import db
from models import GoogleSessionInput, LoginInput, RegisterInput, UserPublic

router = APIRouter(prefix="/api/auth", tags=["authentication"])
SESSION_DAYS = 7
COOKIE_SECURE = os.environ["COOKIE_SECURE"].lower() == "true"


def utc_now():
    return datetime.now(timezone.utc)


async def create_session(user_id: str, response: Response) -> str:
    expires = utc_now() + timedelta(days=SESSION_DAYS)
    token = jwt.encode({"sub": user_id, "exp": expires}, os.environ["JWT_SECRET"], algorithm="HS256")
    await db.user_sessions.insert_one({
        "session_token": token, "user_id": user_id,
        "expires_at": expires.isoformat(), "created_at": utc_now().isoformat(),
    })
    response.set_cookie(
        "session_token", token, max_age=SESSION_DAYS * 86400, httponly=True,
        secure=COOKIE_SECURE, samesite="none" if COOKIE_SECURE else "lax", path="/",
    )
    return token


async def current_user(request: Request) -> dict:
    token = request.cookies.get("session_token")
    authorization = request.headers.get("Authorization", "")
    if not token and authorization.startswith("Bearer "):
        token = authorization[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=401, detail="Session not found")
    expires_at = datetime.fromisoformat(session["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < utc_now():
        await db.user_sessions.delete_one({"session_token": token})
        raise HTTPException(status_code=401, detail="Session expired")
    user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@router.post("/register", response_model=UserPublic)
async def register(payload: RegisterInput, response: Response):
    email = payload.email.lower()
    if await db.users.find_one({"email": email}, {"_id": 0}):
        raise HTTPException(status_code=409, detail="An account already exists for this email")
    user = {
        "user_id": f"user_{uuid.uuid4().hex[:12]}", "email": email,
        "name": payload.name.strip(), "picture": None, "auth_provider": "email",
        "password_hash": bcrypt.hashpw(payload.password.encode(), bcrypt.gensalt()).decode(),
        "created_at": utc_now().isoformat(),
    }
    await db.users.insert_one(user.copy())
    await create_session(user["user_id"], response)
    return UserPublic(**user)


@router.post("/login", response_model=UserPublic)
async def login(payload: LoginInput, response: Response):
    user = await db.users.find_one({"email": payload.email.lower()}, {"_id": 0})
    if not user or not user.get("password_hash") or not bcrypt.checkpw(payload.password.encode(), user["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    await create_session(user["user_id"], response)
    return UserPublic(**user)


@router.post("/google/session", response_model=UserPublic)
async def google_session(payload: GoogleSessionInput, response: Response):
    def fetch_session():
        return requests.get(
            "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
            headers={"X-Session-ID": payload.session_id}, timeout=20,
        )
    result = await asyncio.to_thread(fetch_session)
    if result.status_code != 200:
        raise HTTPException(status_code=401, detail="Google sign-in could not be verified")
    data = result.json()
    user = await db.users.find_one({"email": data["email"].lower()}, {"_id": 0})
    if user:
        await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"name": data["name"], "picture": data.get("picture")}})
        user.update({"name": data["name"], "picture": data.get("picture")})
    else:
        user = {
            "user_id": f"user_{uuid.uuid4().hex[:12]}", "email": data["email"].lower(),
            "name": data["name"], "picture": data.get("picture"),
            "auth_provider": "google", "created_at": utc_now().isoformat(),
        }
        await db.users.insert_one(user.copy())
    expires = utc_now() + timedelta(days=SESSION_DAYS)
    await db.user_sessions.insert_one({
        "session_token": data["session_token"], "user_id": user["user_id"],
        "expires_at": expires.isoformat(), "created_at": utc_now().isoformat(),
    })
    response.set_cookie("session_token", data["session_token"], max_age=SESSION_DAYS * 86400, httponly=True, secure=COOKIE_SECURE, samesite="none" if COOKIE_SECURE else "lax", path="/")
    return UserPublic(**user)


@router.get("/me", response_model=UserPublic)
async def me(request: Request):
    return UserPublic(**await current_user(request))


@router.post("/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get("session_token")
    authorization = request.headers.get("Authorization", "")
    if not token and authorization.startswith("Bearer "):
        token = authorization[7:]
    if token:
        await db.user_sessions.delete_one({"session_token": token})
    response.delete_cookie("session_token", path="/", secure=COOKIE_SECURE, samesite="none" if COOKIE_SECURE else "lax")
    return {"message": "Signed out"}