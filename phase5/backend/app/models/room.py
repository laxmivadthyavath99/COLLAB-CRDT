from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Set
from fastapi import WebSocket


@dataclass
class ConnectedClient:
    """Represents a single connected WebSocket client."""
    client_id: str
    websocket: WebSocket
    room_id: str
    username: str
    connected_at: datetime = field(default_factory=datetime.utcnow)
    color: str = "#4A90E2"  # Cursor color for UI


@dataclass
class Room:
    """
    A collaborative editing room.
    Holds the Yjs document state and all connected clients.
    """
    room_id: str
    document_name: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_updated: datetime = field(default_factory=datetime.utcnow)

    # Yjs document state stored as raw bytes (binary Yjs update format)
    ydoc_state: bytes = field(default_factory=bytes)

    # client_id -> ConnectedClient
    clients: Dict[str, ConnectedClient] = field(default_factory=dict)

    def client_count(self) -> int:
        return len(self.clients)

    def is_empty(self) -> bool:
        return len(self.clients) == 0

    def get_client_ids(self) -> Set[str]:
        return set(self.clients.keys())
