import asyncio
import json
import logging
import uuid
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect

from app.services.document_store import document_store

logger = logging.getLogger(__name__)

# Yjs sync message types (matches y-protocols/sync)
MSG_SYNC_STEP1 = 0   # Client sends its state vector
MSG_SYNC_STEP2 = 1   # Server replies with missing updates
MSG_UPDATE     = 2   # Incremental document update

# Awareness message type
MSG_AWARENESS  = 3   # Cursor positions, user presence


class ConnectionManager:
    """
    Manages WebSocket lifecycle and the Yjs sync protocol.

    Yjs Sync Protocol (2-step handshake):
    1. New client connects → server sends SYNC_STEP1 (server's state vector)
    2. Client replies with SYNC_STEP2 (updates server is missing)
    3. Server replies with SYNC_STEP2 (updates client is missing)
    4. Both sides are in sync → stream MSG_UPDATE for live edits
    """

    async def connect(
        self,
        websocket: WebSocket,
        room_id: str,
        username: str,
        color: str = "#4A90E2",
    ) -> str:
        await websocket.accept()
        client_id = str(uuid.uuid4())

        # Ensure room exists
        await document_store.get_or_create_room(room_id)

        # Register client
        await document_store.add_client(
            room_id=room_id,
            client_id=client_id,
            websocket=websocket,
            username=username,
            color=color,
        )

        # Initiate Yjs sync: send our state vector so client knows what we have
        await self._send_sync_step1(websocket, room_id)

        # Notify others that a new user joined
        await self._broadcast_awareness(room_id, client_id, username, color, joined=True)

        logger.info(f"WebSocket connected: client={client_id} room={room_id} user={username}")
        return client_id

    async def disconnect(self, room_id: str, client_id: str):
        room = document_store.get_room(room_id)
        client = room.clients.get(client_id) if room else None

        await document_store.remove_client(room_id, client_id)

        if client:
            await self._broadcast_awareness(
                room_id, client_id, client.username, client.color, joined=False
            )

        logger.info(f"WebSocket disconnected: client={client_id} room={room_id}")

    async def handle_message(self, room_id: str, client_id: str, data: bytes):
        """
        Route incoming binary Yjs messages by type byte.
        """
        if len(data) < 1:
            return

        msg_type = data[0]
        payload = data[1:]

        if msg_type == MSG_SYNC_STEP1:
            # Client sent its state vector → reply with what it's missing
            await self._handle_sync_step1(room_id, client_id, payload)

        elif msg_type == MSG_SYNC_STEP2:
            # Client sent updates we are missing → apply and broadcast
            await self._handle_sync_step2(room_id, client_id, payload)

        elif msg_type == MSG_UPDATE:
            # Live incremental update → apply and broadcast to others
            await self._handle_update(room_id, client_id, payload)

        elif msg_type == MSG_AWARENESS:
            # Cursor/presence update → relay to all other clients
            await self._relay_awareness(room_id, client_id, payload)

        else:
            logger.warning(f"Unknown message type {msg_type} from client {client_id}")

    # ------------------------------------------------------------------ #
    #  Yjs sync protocol handlers
    # ------------------------------------------------------------------ #

    async def _send_sync_step1(self, websocket: WebSocket, room_id: str):
        """Send our state vector to a client (initiates sync)."""
        sv = document_store.get_state_vector(room_id) or b""
        msg = bytes([MSG_SYNC_STEP1]) + sv
        try:
            await websocket.send_bytes(msg)
        except Exception as e:
            logger.error(f"Failed to send sync_step1: {e}")

    async def _handle_sync_step1(self, room_id: str, client_id: str, client_sv: bytes):
        """
        Client sent its state vector.
        We reply with SYNC_STEP2 = updates the client is missing.
        """
        room = document_store.get_room(room_id)
        if not room:
            return

        client = room.clients.get(client_id)
        if not client:
            return

        # Compute what the client is missing
        diff = document_store.encode_update_from_state(room_id, client_sv) or b""
        msg = bytes([MSG_SYNC_STEP2]) + diff
        try:
            await client.websocket.send_bytes(msg)
        except Exception as e:
            logger.error(f"Failed to send sync_step2 to {client_id}: {e}")

    async def _handle_sync_step2(self, room_id: str, client_id: str, update: bytes):
        """
        Client sent updates we were missing.
        Apply to our document (but don't re-broadcast — client already has these).
        """
        if update:
            document_store.apply_update(room_id, update)

    async def _handle_update(self, room_id: str, client_id: str, update: bytes):
        """
        Live incremental update from a client.
        Apply to document and broadcast to all OTHER clients.
        """
        if not update:
            return

        success = document_store.apply_update(room_id, update)
        if not success:
            return

        # Broadcast to everyone else in the room
        await self._broadcast_update(room_id, client_id, update)

    # ------------------------------------------------------------------ #
    #  Broadcasting helpers
    # ------------------------------------------------------------------ #

    async def _broadcast_update(self, room_id: str, sender_id: str, update: bytes):
        """Send a Yjs update to all clients except the sender."""
        room = document_store.get_room(room_id)
        if not room:
            return

        msg = bytes([MSG_UPDATE]) + update
        disconnected = []

        for cid, client in room.clients.items():
            if cid == sender_id:
                continue
            try:
                await client.websocket.send_bytes(msg)
            except Exception:
                disconnected.append(cid)

        for cid in disconnected:
            await document_store.remove_client(room_id, cid)

    async def _broadcast_awareness(
        self, room_id: str, client_id: str, username: str, color: str, joined: bool
    ):
        """Broadcast user presence (join/leave) as a JSON awareness message."""
        room = document_store.get_room(room_id)
        if not room:
            return

        payload = json.dumps({
            "type": "awareness",
            "client_id": client_id,
            "username": username,
            "color": color,
            "joined": joined,
        }).encode()

        msg = bytes([MSG_AWARENESS]) + payload

        for cid, client in room.clients.items():
            if cid == client_id:
                continue
            try:
                await client.websocket.send_bytes(msg)
            except Exception:
                pass

    async def _relay_awareness(self, room_id: str, sender_id: str, payload: bytes):
        """Relay awareness (cursor) update to all other clients."""
        room = document_store.get_room(room_id)
        if not room:
            return

        msg = bytes([MSG_AWARENESS]) + payload

        for cid, client in room.clients.items():
            if cid == sender_id:
                continue
            try:
                await client.websocket.send_bytes(msg)
            except Exception:
                pass


# Singleton
connection_manager = ConnectionManager()
