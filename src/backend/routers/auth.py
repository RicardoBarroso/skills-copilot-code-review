"""
Authentication endpoints for the High School Management System API
"""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Dict, Any, Optional

from fastapi import APIRouter, Cookie, HTTPException, Request, Response

from ..database import sessions_collection, teachers_collection, verify_password

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)


SESSION_COOKIE = "school_session"
SESSION_DURATION = timedelta(hours=12)


def require_session(school_session: Optional[str] = Cookie(None)) -> Dict[str, Any]:
    if not school_session:
        raise HTTPException(status_code=401, detail="Authentication required")
    token_hash = hashlib.sha256(school_session.encode()).hexdigest()
    session = sessions_collection.find_one({
        "_id": token_hash, "expires_at": {"$gt": datetime.now(timezone.utc)}
    })
    teacher = teachers_collection.find_one({"_id": session["username"]}) if session else None
    if not teacher:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    return teacher


@router.post("/login")
def login(username: str, password: str, request: Request, response: Response) -> Dict[str, Any]:
    """Login a teacher account"""
    # Find the teacher in the database
    teacher = teachers_collection.find_one({"_id": username})

    # Verify password using Argon2 verifier from database.py
    if not teacher or not verify_password(teacher.get("password", ""), password):
        raise HTTPException(
            status_code=401, detail="Invalid username or password")

    token = secrets.token_urlsafe(32)
    sessions_collection.insert_one({
        "_id": hashlib.sha256(token.encode()).hexdigest(),
        "username": teacher["username"],
        "expires_at": datetime.now(timezone.utc) + SESSION_DURATION,
    })
    response.set_cookie(
        SESSION_COOKIE, token, max_age=int(SESSION_DURATION.total_seconds()),
        httponly=True, samesite="strict", secure=request.url.scheme == "https",
    )
    # Return teacher information (excluding password)
    return {
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"]
    }


@router.get("/check-session")
def check_session(school_session: Optional[str] = Cookie(None)) -> Dict[str, Any]:
    """Check the authenticated session."""
    teacher = require_session(school_session)
    return {
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"]
    }


@router.post("/logout")
def logout(response: Response, school_session: Optional[str] = Cookie(None)) -> Dict[str, str]:
    if school_session:
        sessions_collection.delete_one({"_id": hashlib.sha256(school_session.encode()).hexdigest()})
    response.delete_cookie(SESSION_COOKIE)
    return {"message": "Logged out"}
