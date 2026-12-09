from fastapi import HTTPException
from src.supabase_client import supabase
from src.helpers.get_cards import get_cards
import random


class Cards:
    def __init__(self):
        self.cards3 = []
        self.cards4 = []
        self.cards5 = []
        self.cards3_pos = 0
        self.cards4_pos = 0
        self.cards5_pos = 0
        self.loaded = False


    async def load(self):
        if(self.loaded):
            return
        
        await self.load_cards()

        self.loaded = True



    async def load_cards(self):
        self.cards3 = await get_cards(3)
        random.shuffle(self.cards3)    
        
        self.cards4 = await get_cards(4)
        random.shuffle(self.cards4)
        
        self.cards5 = await get_cards(5)
        random.shuffle(self.cards5)



    async def select_card(self, score):
        if score == 3:
            if self.cards3_pos >= len(self.cards3):
                self.cards3 = await get_cards(3)
                random.shuffle(self.cards3)
                self.cards3_pos = 0

            card = self.cards3[self.cards3_pos]
            self.cards3_pos += 1
            return card
        if score == 4:
            if self.cards4_pos >= len(self.cards4):
                self.cards4 = await get_cards(5)
                random.shuffle(self.cards4)
                self.cards4_pos = 0
        
            card = self.cards4[self.cards4_pos]
            self.cards4_pos += 1
            return card
        if score == 5:
            if self.cards5_pos >= len(self.cards5):
                self.cards5 = await get_cards(5)
                random.shuffle(self.cards5)
                self.cards5_pos = 0
        
            card = self.cards5[self.cards5_pos]
            self.cards5_pos += 1
            return card

        

    async def get_card(self, score: int, field: str):
        try:
            if score not in range(3, 6):
                raise HTTPException(
                        status_code=400
                    )
             
            card = await self.select_card(score)

            obj: dict = {
                "ok": True,
                "word": card[field]
            }
        
            return obj
        
        except HTTPException:
            raise

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=str(e)
            )