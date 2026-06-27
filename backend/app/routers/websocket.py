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
    """WebSocket endpoint for real-time collaboration."""
    
    logger.info(f"🔌 WebSocket connection attempt")
    logger.info(f"   Room: {room_id}")
    logger.info(f"   User: {username}")
    logger.info(f"   Origin: {websocket.headers.get('origin', 'unknown')}")
    
    client_id = None
    try:
        # DON'T call accept here - let connection_manager handle it
        # The connection_manager will accept the WebSocket
        
        # Connect to the room
        client_id = await connection_manager.connect(
            websocket=websocket,
            room_id=room_id,
            username=username,
            color=color,
        )
        logger.info(f"✅ Client {client_id} connected to room {room_id}")
        
        # Handle incoming messages
        while True:
            data = await websocket.receive_bytes()
            await connection_manager.handle_message(room_id, client_id, data)
            
    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected from room {room_id}")
        
    except Exception as e:
        logger.error(f"Error in WebSocket handler: {e}", exc_info=True)
        try:
            await websocket.close(code=1000)
        except:
            pass
            
    finally:
        if client_id:
            await connection_manager.disconnect(room_id, client_id)
            logger.info(f"Client {client_id} cleanup completed")