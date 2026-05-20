from pydantic import BaseModel
from typing import Optional


class TaskCreate(BaseModel):

    title: str
    description: Optional[str] = None
    owner_id: int


class TaskResponse(BaseModel):

    id: int
    title: str
    description: Optional[str]
    status: str
    owner_id: int

    class Config:
        from_attributes = True

class TaskStatusUpdate(BaseModel):

    status: str