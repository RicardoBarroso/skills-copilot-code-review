"""
Announcement endpoints for the High School Management System API.
"""

from datetime import date
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..database import announcements_collection, teachers_collection


router = APIRouter(prefix="/announcements", tags=["announcements"])


class AnnouncementInput(BaseModel):
    message: str = Field(min_length=1)
    start_date: Optional[str] = None
    expiration_date: str


def require_teacher(username: Optional[str]) -> Dict[str, Any]:
    if not username:
        raise HTTPException(status_code=401, detail="Authentication required")
    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")
    return teacher


def serialize(announcement: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": announcement["_id"],
        "message": announcement["message"],
        "start_date": announcement.get("start_date"),
        "expiration_date": announcement["expiration_date"],
    }


def validate_dates(start_date: Optional[str], expiration_date: str) -> None:
    try:
        expiration = date.fromisoformat(expiration_date)
        start = date.fromisoformat(start_date) if start_date else None
    except ValueError:
        raise HTTPException(status_code=422, detail="Dates must use YYYY-MM-DD format")
    if start and start > expiration:
        raise HTTPException(status_code=422, detail="Start date cannot be after expiration date")


@router.get("", response_model=List[Dict[str, Any]])
def get_announcements(
    manage: bool = False,
    teacher_username: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    today = date.today().isoformat()
    if manage:
        require_teacher(teacher_username)
        announcements = announcements_collection.find({})
    else:
        announcements = announcements_collection.find({
            "$and": [
                {"$or": [{"start_date": {"$exists": False}}, {"start_date": None}, {"start_date": {"$lte": today}}]},
                {"expiration_date": {"$gte": today}},
            ]
        })
    return [serialize(item) for item in announcements]


@router.post("", response_model=Dict[str, Any])
def create_announcement(
    announcement: AnnouncementInput,
    teacher_username: Optional[str] = Query(None),
) -> Dict[str, Any]:
    require_teacher(teacher_username)
    validate_dates(announcement.start_date, announcement.expiration_date)
    item = {
        "_id": str(uuid4()),
        "message": announcement.message.strip(),
        "start_date": announcement.start_date or None,
        "expiration_date": announcement.expiration_date,
    }
    if not item["message"]:
        raise HTTPException(status_code=422, detail="Message is required")
    announcements_collection.insert_one(item)
    return serialize(item)


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    announcement: AnnouncementInput,
    teacher_username: Optional[str] = Query(None),
) -> Dict[str, Any]:
    require_teacher(teacher_username)
    validate_dates(announcement.start_date, announcement.expiration_date)
    item = {
        "message": announcement.message.strip(),
        "start_date": announcement.start_date or None,
        "expiration_date": announcement.expiration_date,
    }
    if not item["message"]:
        raise HTTPException(status_code=422, detail="Message is required")
    result = announcements_collection.update_one({"_id": announcement_id}, {"$set": item})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return {"id": announcement_id, **item}


@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    teacher_username: Optional[str] = Query(None),
) -> Dict[str, str]:
    require_teacher(teacher_username)
    result = announcements_collection.delete_one({"_id": announcement_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return {"message": "Announcement deleted"}
