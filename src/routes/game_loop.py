from fastapi import APIRouter
from src.supabase_client import supabase
from src.managers import card_manager, game_manager, game_connection_manager

router = APIRouter(prefix="/game")
connection_manager = game_connection_manager

@router.post("/get-card")
async def get_card(score: int):
    await card_manager.load()
    card = await card_manager.get_card(score)

    return card

@router.post("/check-answer")
async def check_answer(room_id: str, word: str, answer: str, answering_team_id, score, open):
    
    await game_manager.load(room_id)
    
    answer_res = await game_manager.check_answer(word, answer, answering_team_id, score, open)

    if answer_res.message == "next round":
        connection_manager.broadcast(room_id, {
            "answer_res": answer_res
        })
    else:
        connection_manager.broadcast(room_id, {
            "answer_res": answer_res
        })



        