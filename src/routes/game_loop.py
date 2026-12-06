from fastapi import APIRouter
from src.supabase_client import supabase
from src.managers import card_manager, game_manager, game_connection_manager
from src.models import CheckAnswerReques

router = APIRouter(prefix="/game")
connection_manager = game_connection_manager

@router.get("/get-card")
async def get_card(score: int):
    await card_manager.load()
    card = await card_manager.get_card(score)

    return card

@router.post("/check-answer")
async def check_answer(data: CheckAnswerReques):
    
    await game_manager.load(data.room_id)
    
    answer_res = await game_manager.check_answer(data.word, data.answer, data.answering_team_id, data.score, data.open)

    await connection_manager.broadcast(data.room_id, {
        "answer_res": answer_res
    })

    return answer_res



        