from pydantic import BaseModel, field_validator
from .team import Team
from .game_state import GameState
from .player import Player

class Room(BaseModel):
    id: str
    creator: Player
    name: str
    teams: list[Team] = []
    state: GameState = GameState.LOBBY
    lobby: list[Player] = []
    ready_players: dict[str, bool] = {}
    countdown_running: bool = False
    countdown_seconds: int = 5
    card_state: dict[str, int] = {
        "card_3": 0,
        "card_4": 0,
        "card_5": 0
    }
    current_team: dict[str, int] = {
        "team": 0,
        "player": 0
    }

    @field_validator("lobby")
    def validate_team(cls, lobby, self):
        if len(lobby) > 8:
            raise ValueError("Room is full. Maximum players: 8")
        return lobby

    def add_team(self, team: Team):
        self.teams.append(team)

    def add_player(self, player:Player):
        self.lobby.append(player)

    def get_team(self, team_id: str) -> Team | None:
        for team in self.teams:
            if team.id == team_id:
                return team
        return None

    def validate_teams_ready(self):
        if len(self.teams) < 2:
            raise ValueError("Room must have at least 2 teams.")

        for team in self.teams:
            if len(team.players) < 1:
                raise ValueError(f"Team '{team.name}' must have at least 1 player.")

        return True

    def set_player_ready(self, player_id: str, value: bool):
        self.ready_players[player_id] = value

    def all_players_ready(self) -> bool:
        return len(self.ready_players) > 0 and all(self.ready_players.values())

    def all_teams_ready(self) -> bool:
        return len(self.teams) > 0 and all(team.ready for team in self.teams)

    def can_auto_start(self) -> bool:
        try:
            self.validate_teams_ready()
        except ValueError:
            return False

        if not self.all_players_ready():
            return False

        if not self.all_teams_ready():
            return False

        return True

    async def broadcast(self, data: dict):
        dead = []

        for ws in self.connections:
            try:
                await ws.send_json(data)
            except:
                dead.append(ws)

        for ws in dead:
            self.connections.remove(ws)