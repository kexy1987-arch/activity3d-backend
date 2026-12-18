from fastapi import WebSocket, WebSocketDisconnect, APIRouter
from src.helpers import get_room_or_404, send_room_list, get_game
from src.supabase_client import supabase
from src.managers import room_manager, connection_manager, game_connection_manager


manager = connection_manager
game_connection = game_connection_manager
router = APIRouter(prefix="/ws")

# -------------------------
# Room WebSocket endpoint
# -------------------------

@router.websocket("/rooms/{room_id}")
async def room_websocket(websocket: WebSocket, room_id: str):
    player_id = websocket.query_params.get("player_id")
    await manager.connect(room_id, websocket, player_id)
    room = get_room_or_404(room_id)

    await manager.broadcast(room_id, {
        "event": "New Connection",
        "room": room,
        })

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(room_id, websocket)

# -------------------------
# Room List WebSocket endpoint
# -------------------------

@router.websocket("/rooms")
async def rooms_ws(websocket: WebSocket):

    await room_manager.connect(websocket)

    await send_room_list(websocket);

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await room_manager.disconnect(websocket)

# -------------------------
# Game WebSocket endpoint
# -------------------------

@router.websocket("/game/{room_id}")
async def game_ws(websocket: WebSocket, room_id: str, player_id: str):

    room = get_room_or_404(room_id)
    game = await get_game(room_id)

    current_team_index = game.current_team_index;
    current_player_index = game.current_player_index
    teams = game.get_teams()
    room["teams"] = teams

    await game_connection.connect(room_id, websocket, player_id, room, current_team_index, current_player_index)

    try:
        while True:
            data = await websocket.receive_json()

            if data["event"] == "camera":
                await game_connection.send_to_others(
                    room_id,
                    player_id,
                    {
                        "event": "camera",
                        "type": data["type"],
                        "from_player_id": player_id,
                        "offer": data.get("offer"),
                        "answer": data.get("answer"),
                        "candidate": data.get("candidate"),
                    }
                )

            if data["event"] == "drawing":
                await game_connection.send_to_others(
                    room_id,
                    player_id,
                    {
                        "event": "drawing",
                        "pos": data["pos"]
                    }
                )

            if data["event"] == "start_drawing":
                await game_connection.send_to_others(
                    room_id,
                    player_id,
                    {
                        "event": "start_drawing",
                        "pos": data["pos"]
                    }
                )

            if data["event"] == "clear_canvas":
                await game_connection.send_to_others(
                    room_id,
                    player_id,
                    {
                        "event": "clear_canvas"
                    }
                )

            if data["event"] == "card_selected":
                await game_connection.send_to_others(
                    room_id,
                    player_id,
                    {
                        "event": "card_selected"
                    }
                )

    except WebSocketDisconnect:
        await game_connection.disconnect(room_id, websocket)

