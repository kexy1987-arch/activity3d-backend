from pydantic import BaseModel

class CheckAnswerReques(BaseModel):
    room_id: str
    word: str
    answer: str
    answering_team_id: str
    score: int
    open: bool