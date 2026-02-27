"""
RAG Test Harness — Notifications API
WebSocket endpoint for real-time notifications.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.notifications import manager

router = APIRouter(tags=["Notifications"])


@router.websocket("/ws/notifications")
async def websocket_notifications(websocket: WebSocket):
    """WebSocket endpoint for real-time evaluation notifications."""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Client heartbeat / ping
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
