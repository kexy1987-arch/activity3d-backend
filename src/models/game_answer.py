from pydantic import BaseModel

class Answer(BaseModel):
    answer : str | None = None
    score : int
    current_team_id: str | None = None
    current_player_id: str | None = None

    