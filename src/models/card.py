from pydantic import BaseModel

class CardField:
    word: str
    open: bool

class Card(BaseModel):
    id: int
    enabled: bool
    field1: CardField
    field2: CardField
    field3: CardField
    field4: CardField
    field5: CardField
    field6: CardField
