from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status
from app.models.complaint import Complaint
from app.models.activity_log import ActivityLog
from app.models.notification import Notification
from app.models.user import User, UserRole
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate
from app.services.cache_service import CacheService
from app.websocket.manager import manager
import json


class ComplaintService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.cache = CacheService()

    async def _get_or_404(self, complaint_id: int) -> Complaint:
        result = await self.db.execute(
            select(Complaint)
            .options(
                selectinload(Complaint.department),
                selectinload(Complaint.assignee),
                selectinload(Complaint.creator),
                selectinload(Complaint.activity_logs),
            )
            .where(Complaint.id == complaint_id)
        )
        complaint = result.scalar_one_or_none()
        if not complaint:
            raise HTTPException(status_code=404, detail="Complaint not found")
        return complaint

    async def _log_activity(self, complaint_id: int, user_id: int, action: str):
        log = ActivityLog(complaint_id=complaint_id, user_id=user_id, action=action)
        self.db.add(log)

    async def _notify_admins_and_officers(self, message: str, event_type: str):
        result = await self.db.execute(
            select(User).where(User.role.in_([UserRole.ADMIN, UserRole.OFFICER]))
        )
        users = result.scalars().all()
        for user in users:
            notif = Notification(user_id=user.id, message=message, event_type=event_type)
            self.db.add(notif)

        await self.db.flush()
        # Broadcast via WebSocket
        ws_message = json.dumps({"event": event_type, "message": message})
        await manager.broadcast(ws_message)

    async def create(self, payload: ComplaintCreate, current_user: User) -> Complaint:
        complaint = Complaint(
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            department_id=payload.department_id,
            created_by_id=current_user.id,
        )
        self.db.add(complaint)
        await self.db.flush()
        await self.db.refresh(complaint)

        await self._log_activity(
            complaint.id, current_user.id,
            f"Complaint created by {current_user.name}"
        )
        await self._notify_admins_and_officers(
            f"New complaint: '{payload.title}' filed by {current_user.name}",
            "new_complaint"
        )
        await self.cache.invalidate_pattern("complaints:*")

        result = await self.db.execute(
            select(Complaint)
            .options(
                selectinload(Complaint.department),
                selectinload(Complaint.assignee),
                selectinload(Complaint.creator),
            )
            .where(Complaint.id == complaint.id)
        )
        return result.scalar_one()

    async def update(self, complaint_id: int, payload: ComplaintUpdate, current_user: User) -> Complaint:
        complaint = await self._get_or_404(complaint_id)

        if current_user.role == UserRole.CITIZEN and complaint.created_by_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
        if current_user.role == UserRole.CITIZEN and payload.status is not None:
            raise HTTPException(status_code=403, detail="Citizens cannot change complaint status")

        changes = []
        update_data = payload.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            old_value = getattr(complaint, field)
            if old_value != value:
                changes.append(f"{field}: {old_value} → {value}")
                setattr(complaint, field, value)

        if changes:
            await self._log_activity(
                complaint.id, current_user.id,
                f"Updated by {current_user.name}: {'; '.join(changes)}"
            )

        if payload.status is not None:
            await self._notify_admins_and_officers(
                f"Complaint #{complaint_id} status updated to '{payload.status.value}'",
                "status_update"
            )

        await self.db.flush()
        await self.cache.invalidate_pattern("complaints:*")

        result = await self.db.execute(
            select(Complaint)
            .options(
                selectinload(Complaint.department),
                selectinload(Complaint.assignee),
                selectinload(Complaint.creator),
            )
            .where(Complaint.id == complaint_id)
        )
        return result.scalar_one()
