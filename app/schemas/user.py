from pydantic import BaseModel, EmailStr
from typing import Optional


class UserCreate(BaseModel):

    username: str
    email: EmailStr
    password: str


class UserResponse(BaseModel):

    id: int
    username: str
    email: EmailStr

    class Config:
        from_attributes = True