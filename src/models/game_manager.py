from src.helpers import get_room_or_404
from openai import AsyncOpenAI
import os
from pydantic import BaseModel
from src.supabase_client import supabase

class AnswerCheck(BaseModel):
        correct: bool

class Game:

    def __init__(self):
        self.room: dict = None
        self.teams: list[dict] = []
        self.teams_len: int = 0
        self.current_team_index: int = 0
        self.round: int = 0
        self.current_player_index: int = 0

        self.next_team: dict = None
        self.current_player_id: str = None
        self.finished_teams: list[dict] = []

    def get_teams(self):
        return self.teams

    async def load(self, room_id: str):
        if(not self.room):
            
            room = get_room_or_404(room_id)

            self.room = room
            
            self.teams: list[dict] = room["teams"]
            
            self.teams_len = len(self.teams)

    def set_next_round(self):
        if self.teams[self.current_team_index]["position"] >= 50:
            
            finished_team = self.teams[self.current_team_index]
            
            self.teams = [t for t in self.teams if t != finished_team]
            
            self.teams_len -= 1

            if self.current_team_index >= self.teams_len:
                self.current_team_index = 0

            self.finished_teams.append(finished_team) 


        if(self.teams_len <= 1):
            return {
                "message" : "Game Over",
                "room": self.room,
                "finished_teams": self.finished_teams
            }

        self.current_team_index = (
            self.current_team_index + 1
        ) % self.teams_len

        self.round += 1

        if self.round % self.teams_len == 0 and self.round is not 0:
            
            if self.current_player_index == 0:
                self.current_player_index = len(self.teams[self.current_team_index]["players"]) - 1
            
            else:
                self.current_player_index = 0

        
        
# check answer
    
    async def check_answer(self, word: str, answer: str, answering_team_id: str, score: int, open: bool, room_id: str):
        ai_client = AsyncOpenAI(api_key=os.environ["OPEN_AI_API_KEY"])

        res = await ai_client.responses.parse(
            model = "gpt-4o-mini",
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are a judge in the Activity game. "
                        "Determine whether the answer matches word. "
                        "Accept synonyms, plural/singular forms, common alternative spellings, and close meanings. "
                        "Reject unrelated words. "
                    )
                },
                {
                    "role": "user",
                    "content": f"word: {word.lower().strip()}\nanswer: {answer.lower().strip()}"
                }
            ],
            text_format=AnswerCheck
        )

        is_correct = res.output_parsed.correct
        
        if (is_correct):
            if(open):
                answering_team = next((t for t in self.teams if t["id"] == answering_team_id), None)
                if not answering_team:
                    raise ValueError("Team not found")
                
                answering_team["position"] += score

                supabase.table("rooms").update({"current_word": None}).eq("id", room_id).execute()
                
            else:
                self.teams[self.current_team_index]["position"] += score

            game_over = self.set_next_round()
        
            if(game_over):
                return game_over

            supabase.table("rooms").update({"next_team_index": self.current_team_index, "next_player_index": self.current_player_index}).eq("id", room_id).execute()
        
            return {
                "message": "next round",
                "room": self.room,
                "next_team": self.teams[self.current_team_index],
                "next_player": self.teams[self.current_team_index]["players"][self.current_player_index],
                "is_correct": True,
                "answering_team_id": answering_team_id
            }

        return {
            "message": "wrong answer",
            "is_correct": False,
            "answering_team_id": answering_team_id
        }



