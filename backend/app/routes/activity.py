from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.database import get_db
from app.models.activity_log import ActivityLog
from app.schemas.notification import ActivityLogOut
from app.core.dependencies import require_officer_or_admin
from app.models.user import User

router = APIRouter(prefix="/activity", tags=["Activity Logs"])


@router.get("/complaint/{complaint_id}", response_model=list[ActivityLogOut])
async def get_complaint_activity(
    complaint_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_officer_or_admin),
):
    result = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.complaint_id == complaint_id)
        .order_by(ActivityLog.created_at.desc())
    )
    logs = result.scalars().all()
    return [ActivityLogOut.model_validate(log) for log in logs]
