"""
api/routes/users.py
====================
User profile management endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.database import get_db, UserProfile
from models.schemas import UserProfileCreate, UserProfileResponse, SuccessResponse

router = APIRouter(prefix="/users", tags=["User Profiles"])


@router.post("/", response_model=UserProfileResponse)
async def create_user(profile: UserProfileCreate, db: AsyncSession = Depends(get_db)):
    """Create a new user profile."""
    user = UserProfile(**profile.model_dump())
    db.add(user)
    await db.flush()
    return user


@router.get("/{user_id}", response_model=UserProfileResponse)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    """Get user profile by ID."""
    result = await db.execute(select(UserProfile).where(UserProfile.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}", response_model=UserProfileResponse)
async def update_user(user_id: int, profile: UserProfileCreate, db: AsyncSession = Depends(get_db)):
    """Update user profile."""
    result = await db.execute(select(UserProfile).where(UserProfile.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    for field, value in profile.model_dump().items():
        setattr(user, field, value)
    
    return user


@router.get("/", summary="List all users")
async def list_users(db: AsyncSession = Depends(get_db)):
    """List all user profiles."""
    result = await db.execute(select(UserProfile).order_by(UserProfile.created_at.desc()))
    users = result.scalars().all()
    return {"users": [{"id": u.id, "name": u.name, "role": u.role, "age": u.age} for u in users]}
