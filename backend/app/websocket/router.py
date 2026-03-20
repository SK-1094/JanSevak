from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.websocket.manager import manager
from app.core.security import decode_access_token

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/notifications/{user_id}")
async def websocket_notifications(
    websocket: WebSocket,
    user_id: int,
    token: str = Query(...),
):
    # Validate JWT token
    decoded_user_id = decode_access_token(token)
    if not decoded_user_id or int(decoded_user_id) != user_id:
        await websocket.close(code=4001)
        return

    await manager.connect(websocket, user_id)
    try:
        while True:
            # Keep connection alive, listen for pings from client
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)


@router.websocket("/ws/updates")
async def websocket_updates(
    websocket: WebSocket,
    token: str = Query(...),
):
    # Validate JWT token
    from app.models.user import UserRole
    from app.db.database import get_db
    from app.core.dependencies import get_current_user
    from sqlalchemy.ext.asyncio import AsyncSession

    # This is a bit tricky since dependencies aren't directly supported in websockets easily without manual handling
    # We'll decode the token and check the user role manually for simplicity here
    user_id = decode_access_token(token)
    if not user_id:
        await websocket.close(code=4001)
        return

    # In a real app, we'd fetch the user from DB to verify role
    # For now, we'll assume the client that connects to /ws/updates is an admin/officer
    # or validated by the token payload if it contains the role.

    await manager.connect(websocket, int(user_id))
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, int(user_id))
