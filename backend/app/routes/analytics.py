from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.database import get_db
from app.models.complaint import Complaint, ComplaintStatus, ComplaintPriority
from app.models.department import Department
from app.models.user import User
from app.core.dependencies import require_officer_or_admin

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_overview(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_officer_or_admin),
):
    # Total complaints by status
    status_result = await db.execute(
        select(Complaint.status, func.count(Complaint.id).label("count"))
        .group_by(Complaint.status)
    )
    status_counts = {row.status.value: row.count for row in status_result}

    # Total complaints by priority
    priority_result = await db.execute(
        select(Complaint.priority, func.count(Complaint.id).label("count"))
        .group_by(Complaint.priority)
    )
    priority_counts = {row.priority.value: row.count for row in priority_result}

    # Complaints by department
    dept_result = await db.execute(
        select(Department.name, func.count(Complaint.id).label("count"))
        .join(Complaint, Complaint.department_id == Department.id, isouter=True)
        .group_by(Department.name)
    )
    dept_counts = {row.name: row.count for row in dept_result}

    # Total users
    user_count_result = await db.execute(select(func.count(User.id)))
    total_users = user_count_result.scalar()

    # Total complaints
    total_result = await db.execute(select(func.count(Complaint.id)))
    total_complaints = total_result.scalar()

    return {
        "total_complaints": total_complaints,
        "total_users": total_users,
        "by_status": {
            "pending": status_counts.get("pending", 0),
            "in_progress": status_counts.get("in_progress", 0),
            "resolved": status_counts.get("resolved", 0),
            "closed": status_counts.get("closed", 0),
        },
        "by_priority": {
            "low": priority_counts.get("low", 0),
            "medium": priority_counts.get("medium", 0),
            "high": priority_counts.get("high", 0),
        },
        "by_department": dept_counts,
    }
