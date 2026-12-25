from fastapi import APIRouter
from src.supabase_client import supabase
from fastapi import HTTPException
from pydantic import BaseModel
from typing import Any

class MapObjectReq(BaseModel):
    list: list[dict[str, Any]]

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

@router.post("/board/map_objects")
async def update_map_objects(data: MapObjectReq):

    try:
        req = supabase.table("board").upsert({"id": 1, "objects": data.list}).execute()

        if req.data:
            return {
                "ok": True,
                "message": "Map Updated"
            }

        raise HTTPException(
            status_code=500,
            detail="Update failed"
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@router.get("/board/get_map_objects")
async def get_map_objects():

    try:
        req = supabase.table("board").select("objects").eq("id", 1).single().execute()

        if req.data:
            return {
                "ok": True,
                "list": req.data
            }

        raise HTTPException(
            status_code=500,
            detail="Load failed"
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )