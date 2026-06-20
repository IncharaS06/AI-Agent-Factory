from fastapi import WebSocket

SocketKey = tuple[str, str]


class WebSocketManager:
    def __init__(self) -> None:
        self._sockets: dict[SocketKey, WebSocket] = {}

    async def connect(self, *, project_id: str, run_id: str, websocket: WebSocket) -> None:
        key = (project_id, run_id)
        existing = self._sockets.get(key)
        if existing is not None:
            await existing.close(code=4409, reason="Replaced by a newer HITL connection")
        self._sockets[key] = websocket

    def disconnect(self, *, project_id: str, run_id: str, websocket: WebSocket) -> None:
        key = (project_id, run_id)
        if self._sockets.get(key) is websocket:
            self._sockets.pop(key, None)


websocket_manager = WebSocketManager()
