from fastapi import APIRouter
from src.supabase_client import supabase
from src.managers import card_manager, game_manager, game_connection_manager
from src.models import CheckAnswerReques
from src.helpers import get_game

router = APIRouter(prefix="/game")
connection_manager = game_connection_manager

@router.get("/get-card")
async def get_card(score: int, field: str, room_id):
    await card_manager.load()
    word = await card_manager.get_card(score, field)
    supabase.table("rooms").update({"current_word": word["word"]["word"]}).eq("id", room_id).execute()
    return word

@router.post("/check-answer")
async def check_answer(data: CheckAnswerReques):
    
    game = await get_game(data.room_id)

    word = supabase.table("rooms").select("current_word").eq("id", data.room_id).single().execute().data["current_word"]

    print("word:", word)
    
    answer_res = await game.check_answer(word, data.answer, data.answering_team_id, data.score, data.open, data.room_id)

    await connection_manager.broadcast(data.room_id, {
        "answer_res": answer_res
    })

    return answer_res



        