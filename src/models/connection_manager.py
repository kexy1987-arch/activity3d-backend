from fastapi import WebSocket
from src.supabase_client import supabase
from fastapi import HTTPException


def get_room_or_404(room_id: str) -> dict:
    result = supabase.table("rooms").select("*").eq("id", room_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Room not found")
    return result.data[0]

# -----------------------------
# Room connection manager
# -----------------------------

class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, list[dict]] = {}
        self.active_players: list[str] = []

    async def connect(self, room_id: str, websocket: WebSocket, player_id: str):
            await websocket.accept()
            
            self.active_players.append({
                "room_id": room_id, 
                "player_id": player_id
                })
            
            self.rooms.setdefault(room_id, []).append({
                "ws": websocket,
                "player_id": player_id,
                })
            
            await self.broadcast(room_id, {
                "event": "player_joined",
                "connected_player_id": player_id,
                "active_player_ids": [p["player_id"] for p in self.active_players if p["room_id"] == room_id]
            })
        

    async def disconnect(self, room_id: str, websocket: WebSocket):
        if room_id not in self.rooms:
            return

        disconnected_player = None
        for conn in self.rooms[room_id]:
            if conn["ws"] is websocket:
                disconnected_player = conn["player_id"]
                break

        if disconnected_player in self.active_players:
            self.active_players = [p for p in self.active_players if not (
                p["player_id"] == disconnected_player
                and p["room_id"] == room_id
            )]
    
        await self.broadcast(room_id, {
            "event": "player_disconnected",
            "disconnected_player_id": disconnected_player,
            "active_player_ids": self.active_players
        })
        
        self.rooms[room_id] = [
            conn for conn in self.rooms[room_id]
            if conn["ws"] is not websocket
        ]

        

    async def broadcast(self, room_id: str, message: dict):
        conns = self.rooms.get(room_id, [])
        alive_conns = []
        for conn in conns:
            try:
                await conn["ws"].send_json(message)
                alive_conns.append(conn)
            except Exception:
                pass
        self.rooms[room_id] = alive_conns

        return len(alive_conns)

# -----------------------------
# Room list connection manager
# -----------------------------

class RoomListConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active:
            self.active.remove(websocket)

    async def broadcast(self, message: str):
        for ws in self.active:
            await ws.send_json(message)

# -------------------------------
# Game Loop connection manager
# -------------------------------

class GameLoopConnectionManager:
    def __init__(self):
        self.rooms: dict[str, list[dict]] = {}
        self.active_players: list[dict] = []

    async def connect(self, room_id: str, websocket: WebSocket, player_id: str, room, current_team_index: int, current_player_index: int):
        await websocket.accept()

        if any( p["room_id"] == room_id and p["player_id"] == player_id for p in self.active_players ):
            return
        
        self.active_players.append({
            "room_id": room_id, 
            "player_id": player_id
            })
        
        self.rooms.setdefault(room_id, []).append({
            "ws": websocket,
            "player_id": player_id,
            })
        
        await self.broadcast(room_id, {
            "event": "player_joined",
            "connected_player_id": player_id,
            "room": room,
            "active_player_ids": [p["player_id"] for p in self.active_players if p["room_id"] == room_id],
            "current_team_index": current_team_index,
            "current_player_index": current_player_index
        })
        

    async def disconnect(self, room_id: str, websocket: WebSocket):
        if room_id not in self.rooms:
            return

        disconnected_player = None

        for conn in self.rooms[room_id]:
            if conn["ws"] is websocket:
                disconnected_player = conn["player_id"]
                break

        
        self.active_players = [p for p in self.active_players if not (
            p["player_id"] == disconnected_player
            and p["room_id"] == room_id
        )]
    
        await self.broadcast(room_id, {
            "event": "player_disconnected",
            "disconnected_player_id": disconnected_player,
            "active_player_ids": self.active_players
        })
        
        self.rooms[room_id] = [
            conn for conn in self.rooms[room_id]
            if conn["ws"] is not websocket
        ]

        

    async def broadcast(self, room_id: str, message: dict):
        conns = self.rooms.get(room_id, [])
        alive_conns = []
        for conn in conns:
            try:
                await conn["ws"].send_json(message)
                alive_conns.append(conn)
            except Exception:
                pass
        self.rooms[room_id] = alive_conns

        return len(alive_conns)

    async def send_to_player(self, room_id: str, target_id:str, message: dict):
        conns = self.rooms.get(room_id, [])

        for conn in conns:
            if conn["player_id"] == target_id:
                await conn["ws"].send_json(message)
                return

    async def send_to_others(self, room_id: str, sender_id:str, message: dict):
            conns = self.rooms.get(room_id, [])
    
            for conn in conns:
                if conn["player_id"] != sender_id:
                    await conn["ws"].send_json(message)
            
            return
