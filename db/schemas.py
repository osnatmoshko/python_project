# db/schemas.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# למתכון שהמשתמש שולח ב-POST
class RecipeCreate(BaseModel):
    Title: str
    Description: Optional[str] = None
    Ingredients: str
    Instructions: str
    PrepTime: Optional[int] = None
    CategoryId: int
    Images: Optional[str] = None

# למתכון שה-API מחזיר, כולל ID ו-CreatedAt
class RecipeRead(RecipeCreate):
    Id: int
    CreatedAt: datetime

    model_config = {
        "from_attributes": True
    }

# למתכון לעדכון (PUT) – כל השדות אופציונליים
class RecipeUpdate(BaseModel):
    Title: Optional[str] = None
    Description: Optional[str] = None
    Ingredients: Optional[str] = None
    Instructions: Optional[str] = None
    PrepTime: Optional[int] = None
    CategoryId: Optional[int] = None
    Images: Optional[str] = None
