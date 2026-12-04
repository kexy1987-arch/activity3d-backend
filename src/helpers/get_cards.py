from src.supabase_client import supabase
from fastapi import HTTPException

async def get_cards(score: int):
    try:
        req = supabase.table("cards").select("*").eq("score", score).execute();

        if req.data:
            return req.data

        raise HTTPException(
            status_code=500,
            detail="Card list load failed"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )