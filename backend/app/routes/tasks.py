from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.complaint import Complaint, ComplaintStatus
from app.schemas.complaint import ComplaintOut, ComplaintUpdate
from app.models.user import User
from app.core.dependencies import require_officer_or_admin
from app.services.complaint_service import ComplaintService
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/tasks", tags=["Tasks"])

VALID_TRANSITIONS = {
    ComplaintStatus.PENDING: [ComplaintStatus.IN_PROGRESS],
    ComplaintStatus.IN_PROGRESS: [ComplaintStatus.RESOLVED, ComplaintStatus.PENDING],
    ComplaintStatus.RESOLVED: [ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS],
    ComplaintStatus.CLOSED: [],
}


@router.get("/pipeline", response_model=dict)
async def get_pipeline(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_officer_or_admin),
):
    """Return complaints grouped by status for Kanban pipeline."""
    result = await db.execute(
        select(Complaint).options(
            selectinload(Complaint.department),
            selectinload(Complaint.assignee),
            selectinload(Complaint.creator),
        ).order_by(Complaint.created_at.desc())
    )
    complaints = result.scalars().all()

    pipeline = {
        "pending": [],
        "in_progress": [],
        "resolved": [],
        "closed": [],
    }
    for c in complaints:
        pipeline[c.status.value].append(ComplaintOut.model_validate(c).model_dump())

    return pipeline


@router.put("/{complaint_id}/transition", response_model=ComplaintOut)
async def transition_status(
    complaint_id: int,
    new_status: ComplaintStatus,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
):
    """Enforce valid Kanban status transitions."""
    from fastapi import HTTPException
    result = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    complaint = result.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    allowed = VALID_TRANSITIONS.get(complaint.status, [])
    if new_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid transition from '{complaint.status.value}' to '{new_status.value}'. "
                   f"Allowed: {[s.value for s in allowed]}"
        )

    service = ComplaintService(db)
    updated = await service.update(complaint_id, ComplaintUpdate(status=new_status), current_user)
    return ComplaintOut.model_validate(updated)
