from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.services.document_store import document_store

router = APIRouter(prefix="/api", tags=["rooms"])


class CreateRoomRequest(BaseModel):
    room_id: str
    document_name: Optional[str] = "untitled.py"


class RoomResponse(BaseModel):
    room_id: str
    document_name: str
    client_count: int
    created_at: str
    last_updated: str


@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "CollabCRDT Backend"}


@router.get("/rooms")
async def list_rooms():
    """List all active rooms."""
    return {"rooms": document_store.list_rooms()}


@router.post("/rooms", status_code=201)
async def create_room(body: CreateRoomRequest):
    """Pre-create a room (rooms also auto-create on first WebSocket connect)."""
    try:
        room = await document_store.get_or_create_room(body.room_id, body.document_name)
        return {
            "room_id": room.room_id,
            "document_name": room.document_name,
            "client_count": room.client_count(),
            "created_at": room.created_at.isoformat(),
        }
    except RuntimeError as e:
        raise HTTPException(status_code=429, detail=str(e))


@router.get("/rooms/{room_id}")
async def get_room(room_id: str):
    """Get info about a specific room."""
    room = document_store.get_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail=f"Room '{room_id}' not found")
    return {
        "room_id": room.room_id,
        "document_name": room.document_name,
        "client_count": room.client_count(),
        "clients": [
            {
                "client_id": c.client_id,
                "username": c.username,
                "color": c.color,
                "connected_at": c.connected_at.isoformat(),
            }
            for c in room.clients.values()
        ],
        "created_at": room.created_at.isoformat(),
        "last_updated": room.last_updated.isoformat(),
    }


@router.delete("/rooms/{room_id}", status_code=204)
async def delete_room(room_id: str):
    """Delete a room and all its state."""
    room = document_store.get_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail=f"Room '{room_id}' not found")
    await document_store.delete_room(room_id)
