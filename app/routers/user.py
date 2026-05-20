from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.security import hash_password

from app.dependencies.database import get_db

from app.models.user import User

from app.schemas.user import (
    UserCreate,
    UserResponse
)

router = APIRouter(
    prefix="/user",
    tags=["User"]
)

@router.post("/", response_model=UserResponse)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=400, 
            detail="Email already registered"
        )
    
    new_user = User(
        username=user.username,
        email=user.email,
        password=hash_password(user.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return new_user


@router.get(
    "/",
    response_model=list[UserResponse]
)
def get_users(
    db: Session = Depends(get_db)
    ):

    users = db.query(User).all()
    return users

@router.get(
    "/{user_name}",
    response_model=UserResponse
)
def get_user_by_username(
    user_name: str,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.username == user_name
    ).first()

    if not user:

        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    return user