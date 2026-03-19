from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from app.db.database import get_db
from app.models.complaint import Complaint
from app.schemas.complaint import ComplaintOut
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/", response_model=list[ComplaintOut])
async def global_search(
    q: str = Query(..., min_length=2),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    search_term = f"%{q}%"
    query = (
        select(Complaint)
        .options(
            selectinload(Complaint.department),
            selectinload(Complaint.assignee),
            selectinload(Complaint.creator),
        )
        .where(
            or_(
                Complaint.title.ilike(search_term),
                Complaint.description.ilike(search_term),
            )
        )
        .order_by(Complaint.created_at.desc())
        .limit(limit)
    )
    from app.models.user import UserRole
    if current_user.role == UserRole.CITIZEN:
        query = query.where(Complaint.created_by_id == current_user.id)

    result = await db.execute(query)
    complaints = result.scalars().all()
    return [ComplaintOut.model_validate(c) for c in complaints]
