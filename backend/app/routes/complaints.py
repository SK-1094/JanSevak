from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, cast, String
from sqlalchemy.orm import selectinload
from typing import Optional
from app.db.database import get_db
from app.models.complaint import Complaint, ComplaintStatus, ComplaintPriority
from app.models.user import User
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate, ComplaintOut, ComplaintListResponse
from app.core.dependencies import get_current_user, require_officer_or_admin
from app.services.complaint_service import ComplaintService
from app.services.cache_service import CacheService
import json
from app.websocket.manager import manager

router = APIRouter(prefix="/complaints", tags=["Complaints"])


@router.get("/", response_model=ComplaintListResponse)
async def list_complaints(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[ComplaintStatus] = None,
    priority: Optional[ComplaintPriority] = None,
    department_id: Optional[int] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cache_service = CacheService()
    cache_key = f"complaints:{current_user.id}:{page}:{page_size}:{status}:{priority}:{department_id}:{search}"

    if not search:
        cached = await cache_service.get(cache_key)
        if cached:
            return ComplaintListResponse(**json.loads(cached))

    query = select(Complaint).options(
        selectinload(Complaint.department),
        selectinload(Complaint.assignee),
        selectinload(Complaint.creator),
    )

    # Role-based filtering
    from app.models.user import UserRole
    if current_user.role == UserRole.CITIZEN:
        query = query.where(Complaint.created_by_id == current_user.id)

    if status:
        query = query.where(Complaint.status == status)
    if priority:
        query = query.where(Complaint.priority == priority)
    if department_id:
        query = query.where(Complaint.department_id == department_id)
    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Complaint.title.ilike(search_term),
                Complaint.description.ilike(search_term),
            )
        )

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(Complaint.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    complaints = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size
    response = ComplaintListResponse(
        items=[ComplaintOut.model_validate(c) for c in complaints],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )

    if not search:
        await cache_service.set(cache_key, response.model_dump_json())

    return response


@router.post("/", response_model=ComplaintOut, status_code=status.HTTP_201_CREATED)
async def create_complaint(
    payload: ComplaintCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ComplaintService(db)
    complaint = await service.create(payload, current_user)
    # Broadcast event
    await manager.broadcast_event("new_complaint", {
        "id": complaint.id,
        "title": complaint.title,
        "status": complaint.status.value,
        "priority": complaint.priority.value,
        "creator": current_user.full_name
    })
    return ComplaintOut.model_validate(complaint)


@router.get("/{complaint_id}", response_model=ComplaintOut)
async def get_complaint(
    complaint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Complaint)
        .options(
            selectinload(Complaint.department),
            selectinload(Complaint.assignee),
            selectinload(Complaint.creator),
        )
        .where(Complaint.id == complaint_id)
    )
    complaint = result.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    from app.models.user import UserRole
    if current_user.role == UserRole.CITIZEN and complaint.created_by_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return ComplaintOut.model_validate(complaint)


@router.put("/{complaint_id}", response_model=ComplaintOut)
async def update_complaint(
    complaint_id: int,
    payload: ComplaintUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ComplaintService(db)
    complaint = await service.update(complaint_id, payload, current_user)
    # Broadcast event
    event_type = "status_updated" if payload.status else "complaint_updated"
    await manager.broadcast_event(event_type, {
        "id": complaint.id,
        "status": complaint.status.value,
        "priority": complaint.priority.value,
        "assignee": complaint.assignee.full_name if complaint.assignee else None
    })
    return ComplaintOut.model_validate(complaint)


@router.delete("/{complaint_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_complaint(
    complaint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
):
    result = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    complaint = result.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    await db.delete(complaint)
    # Broadcast event
    await manager.broadcast_event("complaint_deleted", {"id": complaint_id})
    cache_service = CacheService()
    await cache_service.invalidate_pattern("complaints:*")
