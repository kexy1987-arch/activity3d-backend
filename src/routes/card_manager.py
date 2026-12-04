from fastapi import APIRouter
from src.supabase_client import supabase
from fastapi import HTTPException

router = APIRouter(prefix="/card-manager")



@router.post("/card-upload")
async def upload(card_data: dict):
    try:
        req = supabase.table("cards").insert(card_data).execute()

        if req.data:
            return {
                "ok": True,
                "message": "Card uploaded"
            }

        raise HTTPException(
            status_code=500,
            detail="Upload failed"
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )