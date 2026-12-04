from src.models.connection_manager import RoomListConnectionManager
from src.models.connection_manager import ConnectionManager
from src.models.connection_manager import GameLoopConnectionManager
from src.models.card_manager import Cards
from src.models.game_manager import Game


connection_manager = ConnectionManager()
room_manager = RoomListConnectionManager()
game_connection_manager = GameLoopConnectionManager()
card_manager = Cards()
game_manager = Game()
