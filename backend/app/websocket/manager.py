from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import asyncio
import json


class ConnectionManager:
    def __init__(self):
        # user_id -> list of websocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            try:
                self.active_connections[user_id].remove(websocket)
            except ValueError:
                pass
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def send_to_user(self, user_id: int, message: str):
        connections = self.active_connections.get(user_id, [])
        dead = []
        for ws in connections:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, user_id)

    async def broadcast(self, message: str):
        all_user_ids = list(self.active_connections.keys())
        tasks = [self.send_to_user(uid, message) for uid in all_user_ids]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def broadcast_event(self, event_type: str, data: dict):
        message = json.dumps({"event": event_type, "data": data})
        await self.broadcast(message)

    def get_connected_users(self) -> List[int]:
        return list(self.active_connections.keys())


manager = ConnectionManager()
