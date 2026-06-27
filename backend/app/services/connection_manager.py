import logging
from typing import Dict, Set
from fastapi import WebSocket
import asyncio

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # roomId -> {clientId: websocket}
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        self.room_locks: Dict[str, asyncio.Lock] = {}

    async def connect(
        self,
        websocket: WebSocket,
        room_id: str,
        username: str,
        color: str,
    ) -> str:
        """Accept WebSocket and add to room."""
        await websocket.accept()
        
        # Create room if it doesn't exist
        if room_id not in self.active_connections:
            self.active_connections[room_id] = {}
            self.room_locks[room_id] = asyncio.Lock()
        
        # Generate client ID
        client_id = f"{username}_{len(self.active_connections[room_id])}"
        
        # Add to room
        self.active_connections[room_id][client_id] = websocket
        
        logger.info(f"✅ Client {client_id} added to room {room_id}")
        logger.info(f"   Room {room_id} now has {len(self.active_connections[room_id])} clients")
        
        return client_id

    async def handle_message(self, room_id: str, client_id: str, data: bytes):
        """Broadcast message to all clients in room."""
        if room_id not in self.active_connections:
            return
        
        # Broadcast to all OTHER clients in the room
        disconnected = []
        async with self.room_locks[room_id]:
            for other_id, other_ws in self.active_connections[room_id].items():
                if other_id != client_id:  # Don't send back to sender
                    try:
                        await other_ws.send_bytes(data)
                    except Exception as e:
                        logger.error(f"Error sending to {other_id}: {e}")
                        disconnected.append(other_id)
            
            # Clean up disconnected clients
            for disconnected_id in disconnected:
                del self.active_connections[room_id][disconnected_id]

    async def disconnect(self, room_id: str, client_id: str):
        """Remove client from room."""
        if room_id in self.active_connections:
            if client_id in self.active_connections[room_id]:
                del self.active_connections[room_id][client_id]
                logger.info(f"Client {client_id} removed from room {room_id}")
                
                # Delete empty rooms
                if not self.active_connections[room_id]:
                    del self.active_connections[room_id]
                    if room_id in self.room_locks:
                        del self.room_locks[room_id]
                    logger.info(f"Room {room_id} is now empty")

connection_manager = ConnectionManager()