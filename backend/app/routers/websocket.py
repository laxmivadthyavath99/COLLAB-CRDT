import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from app.services.connection_manager import connection_manager

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws/{room_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: str,
    username: str = Query(default="Anonymous"),
    color: str = Query(default="#4A90E2"),
):
    """
    WebSocket endpoint for collaborative editing.

    Connect: ws://host/ws/{room_id}?username=Alice&color=%234A90E2

    Binary message protocol:
      byte[0] = message type (0=sync_step1, 1=sync_step2, 2=update, 3=awareness)
      byte[1:] = payload
    """
    client_id = await connection_manager.connect(
        websocket=websocket,
        room_id=room_id,
        username=username,
        color=color,
    )

    try:
        while True:
            # Receive binary Yjs messages
            data = await websocket.receive_bytes()
            await connection_manager.handle_message(room_id, client_id, data)

    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected from room {room_id}")
    except Exception as e:
        logger.error(f"Error in WebSocket handler for client {client_id}: {e}")
    finally:
        await connection_manager.disconnect(room_id, client_id)
