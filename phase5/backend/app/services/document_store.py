import asyncio
import logging
from datetime import datetime
from typing import Dict, Optional
from fastapi import WebSocket

import y_py as Y

from app.models.room import Room, ConnectedClient
from app.core.config import settings

logger = logging.getLogger(__name__)


class DocumentStore:
    """
    Central store for all collaborative rooms and their Yjs documents.

    Each room has:
    - A Y.YDoc instance (live, in-memory CRDT document)
    - A set of connected WebSocket clients
    - The latest serialized state for new joiners (state vector)
    """

    def __init__(self):
        self._rooms: Dict[str, Room] = {}
        self._ydocs: Dict[str, Y.YDoc] = {}
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------ #
    #  Room lifecycle
    # ------------------------------------------------------------------ #

    async def get_or_create_room(self, room_id: str, document_name: str = "untitled.py") -> Room:
        async with self._lock:
            if room_id not in self._rooms:
                if len(self._rooms) >= settings.MAX_ROOMS:
                    raise RuntimeError(f"Max room limit ({settings.MAX_ROOMS}) reached")

                room = Room(room_id=room_id, document_name=document_name)
                self._rooms[room_id] = room

                # Create a fresh Yjs document for this room
                ydoc = Y.YDoc()
                self._ydocs[room_id] = ydoc

                logger.info(f"Created room '{room_id}' with document '{document_name}'")

            return self._rooms[room_id]

    async def delete_room(self, room_id: str):
        async with self._lock:
            self._rooms.pop(room_id, None)
            self._ydocs.pop(room_id, None)
            logger.info(f"Deleted room '{room_id}'")

    def get_room(self, room_id: str) -> Optional[Room]:
        return self._rooms.get(room_id)

    def get_ydoc(self, room_id: str) -> Optional[Y.YDoc]:
        return self._ydocs.get(room_id)

    def list_rooms(self) -> list:
        return [
            {
                "room_id": r.room_id,
                "document_name": r.document_name,
                "client_count": r.client_count(),
                "created_at": r.created_at.isoformat(),
                "last_updated": r.last_updated.isoformat(),
            }
            for r in self._rooms.values()
        ]

    # ------------------------------------------------------------------ #
    #  Client management
    # ------------------------------------------------------------------ #

    async def add_client(
        self,
        room_id: str,
        client_id: str,
        websocket: WebSocket,
        username: str,
        color: str = "#4A90E2",
    ) -> ConnectedClient:
        async with self._lock:
            room = self._rooms.get(room_id)
            if room is None:
                raise ValueError(f"Room '{room_id}' not found")

            if room.client_count() >= settings.MAX_CLIENTS_PER_ROOM:
                raise RuntimeError(f"Room '{room_id}' is full")

            client = ConnectedClient(
                client_id=client_id,
                websocket=websocket,
                room_id=room_id,
                username=username,
                color=color,
            )
            room.clients[client_id] = client
            logger.info(f"Client '{client_id}' ({username}) joined room '{room_id}'")
            return client

    async def remove_client(self, room_id: str, client_id: str):
        async with self._lock:
            room = self._rooms.get(room_id)
            if room:
                room.clients.pop(client_id, None)
                logger.info(f"Client '{client_id}' left room '{room_id}'")

                # Clean up empty rooms
                if room.is_empty():
                    logger.info(f"Room '{room_id}' is empty, scheduling cleanup")

    # ------------------------------------------------------------------ #
    #  Yjs document operations
    # ------------------------------------------------------------------ #

    def apply_update(self, room_id: str, update: bytes) -> bool:
        """Apply a Yjs binary update to the room's document."""
        ydoc = self._ydocs.get(room_id)
        if ydoc is None:
            return False
        try:
            Y.apply_update(ydoc, update)
            room = self._rooms.get(room_id)
            if room:
                room.last_updated = datetime.utcnow()
            return True
        except Exception as e:
            logger.error(f"Failed to apply update to room '{room_id}': {e}")
            return False

    def encode_state_as_update(self, room_id: str) -> Optional[bytes]:
        """Encode the full document state as a Yjs update for new clients."""
        ydoc = self._ydocs.get(room_id)
        if ydoc is None:
            return None
        try:
            return Y.encode_state_as_update(ydoc)
        except Exception as e:
            logger.error(f"Failed to encode state for room '{room_id}': {e}")
            return None

    def get_state_vector(self, room_id: str) -> Optional[bytes]:
        """Get the state vector for sync protocol."""
        ydoc = self._ydocs.get(room_id)
        if ydoc is None:
            return None
        try:
            return Y.encode_state_vector(ydoc)
        except Exception as e:
            logger.error(f"Failed to get state vector for room '{room_id}': {e}")
            return None

    def encode_update_from_state(self, room_id: str, state_vector: bytes) -> Optional[bytes]:
        """Get the diff update from a client's known state vector."""
        ydoc = self._ydocs.get(room_id)
        if ydoc is None:
            return None
        try:
            return Y.encode_state_as_update(ydoc, state_vector)
        except Exception as e:
            logger.error(f"Failed to encode diff for room '{room_id}': {e}")
            return None


# Singleton instance
document_store = DocumentStore()
