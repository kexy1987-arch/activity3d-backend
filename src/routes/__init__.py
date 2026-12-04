from .players import router as create_player_router
from .rooms import router as rooms_router
from .lobby import router as lobby_router
from .teams import router as teams_router
from .websocket import router as websocket_router
from .card_manager import router as game_manager_router
from .game_loop import router as game_loop_router