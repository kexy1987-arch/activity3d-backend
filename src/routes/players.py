from fastapi import APIRouter, HTTPException, Form, File, UploadFile
from src.models import Player, GameState, PlayerCreate, LoginReq
import uuid
from src.supabase_client import supabase
from src.helpers import get_room_or_404, update_room, all_ready, run_countdown, all_players_ready
import asyncio
from datetime import datetime, UTC
import bcrypt # type: ignore
from src.managers import connection_manager

router = APIRouter(prefix="/players")
manager = connection_manager

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

# -------------------------
# Get player
# -------------------------

@router.get("/{player_id}")
def get_player(player_id: str):
    player_req = supabase.table("players").select("*").eq("id", player_id).execute()

    if not player_req.data:
        raise HTTPException(status_code=404, detail="Player not found")

    player = player_req.data[0]

    return player

# -------------------------
# Create player
# -------------------------

@router.post("/create-guest")
def create_guest(player: Player):
    player.id = str(uuid.uuid4())
    player.last_seen = datetime.now(UTC)
    player.auth_id = str(uuid.uuid4())

    supabase.table("players").insert({
        "id": player.id,
        "name": player.name,
        "is_guest": True,
        "auth_id": player.auth_id,
        "room_id": player.room_id,
        "last_seen": player.last_seen.isoformat()
    }).execute()
    
    return player

@router.post("/create-player")
def create_player(data: PlayerCreate):
    player = data.player
    account = data.account

    player.id = str(uuid.uuid4())
    player.last_seen = datetime.now(UTC)
    player.auth_id = str(uuid.uuid4())

    supabase.table("players").insert({
        "id": player.id,
        "name": player.name,
        "is_guest": False,
        "auth_id": player.auth_id,
        "room_id": player.room_id,
        "last_seen": player.last_seen.isoformat()
    }).execute()

    supabase.table("accounts").insert({
        "id": player.auth_id,
        "email": account.email,
        "password_hash": hash_password(account.password)
    }).execute()
    
    return player

# -------------------------
# Player login
# -------------------------

@router.post("/login")
async def login_player(login_req: LoginReq):
    # 1. Find account by email
    resp = supabase.table("accounts").select("*").eq("email", login_req.email).execute()

    if not resp.data:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user = resp.data[0]

    # 2. Verify password
    if not bcrypt.checkpw(login_req.password.encode(), user["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Invalid password")

    # 3. Find linked player
    player_resp = supabase.table("players").select("*").eq("auth_id", user["id"]).execute()

    if not player_resp.data:
        raise HTTPException(status_code=404, detail="Player not found")

    player = player_resp.data[0]

    # 4. Update first_login
    if not player["first_login"]:
        supabase.table("players").update({"first_login": True, "last_seen": datetime.now(UTC).isoformat()}).eq("auth_id", user["id"]).execute()
        player["first_login"] = True
    else:
        supabase.table("players").update({"first_login": False, "last_seen": datetime.now(UTC).isoformat()}).eq("auth_id", user["id"]).execute()
        player["first_login"] = False

    return {"player_id": player["id"]}




# -------------------------
# Player ready
# -------------------------

@router.post("/{room_id}/{player_id}/ready")
async def set_player_ready(room_id: str, player_id: str, value: bool):
    room = get_room_or_404(room_id)

    room_state = GameState(room["state"])

    ready_players = room.get("ready_players", {})
    ready_players[player_id] = value

    player_name = supabase.table("players").select("name").eq("id", player_id).execute().data[0]["name"]

    room["ready_players"] = ready_players

    update_room(room_id, {"ready_players": ready_players})


    await manager.broadcast(room_id, {
        "event": "player_ready",
        "player_id": player_id,
        "value": value,
        "ready_players": ready_players,
        "room": room
    })

    if value is False:
        update_room(room_id, {"state": GameState.LOBBY.value})

        await manager.broadcast(room_id, {
            "event": "countdown_stopped",
            "room": room,
            "message": f"Player {player_name} is now not ready",
            "ready_players": ready_players,
            "state": GameState.LOBBY.value,
            })

        return {
            "message": f"Player {player_name} is now not ready",
            "state": GameState.LOBBY.value,
            "ready_players": ready_players
        }

    if all_ready(room):
        update_room(room_id, {"state": GameState.COUNTDOWN.value})
        asyncio.create_task(run_countdown(room_id))

        await manager.broadcast(room_id, {
            "event": "countdown_started",
            "room": room,
            "message": "Countdown started",
            "state": GameState.COUNTDOWN.value,
            "ready_players": ready_players,
        })

        return {
            "message": "Countdown started",
            "state": GameState.COUNTDOWN.value,
            "ready-players": ready_players
        }

    return {
        "message": f"Player {player_name} is now {'ready' if value else 'not ready'}",
        "ready_players": ready_players,
        "state": room_state.value
    }

# -------------------------
# Player update
# -------------------------

@router.post('/update')
async def player_update(player_id: str = Form(None), name: str = Form(None), avatar_file: UploadFile =  File(None)):
    if player_id is None:
        return {
            "message": "Missing player id"
        }
    
    update_data = {}

    if name is not None:
        update_data["name"] = name

    if avatar_file is not None:
        file_bytes = await avatar_file.read()
        file_path = f"avatars/{player_id}/{avatar_file.filename}"
        supabase.storage.from_("players").upload(file_path, file_bytes, {
            "content-type": avatar_file.content_type,
            "upsert": "true"
        })

        public_url = supabase.storage.from_("players").get_public_url(file_path)
        update_data["avatar_url"] = public_url
        
        

    response = supabase.table("players").update(update_data).eq("id", player_id).execute()

    if response.data:
        return {
            "message": "Updated",
            "player": response.data
        }
        return

    return {
        "message": "Update failed"
    }