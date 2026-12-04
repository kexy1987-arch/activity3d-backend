from src.models.game_store import games
from src.models.game_manager import Game

async def get_game(room_id: str) -> Game:
    if room_id not in games:
        game = Game()
        await game.load(room_id)
        games[room_id] = game
        return game

    return games[room_id]