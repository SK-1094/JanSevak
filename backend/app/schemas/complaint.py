from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.complaint import ComplaintStatus, ComplaintPriority
from app.schemas.user import UserOut
from app.schemas.department import DepartmentOut


class ComplaintCreate(BaseModel):
    title: str
    description: str
    priority: ComplaintPriority = ComplaintPriority.MEDIUM
    department_id: Optional[int] = None


class ComplaintUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ComplaintStatus] = None
    priority: Optional[ComplaintPriority] = None
    department_id: Optional[int] = None
    assigned_to_id: Optional[int] = None


class ComplaintOut(BaseModel):
    id: int
    title: str
    description: str
    status: ComplaintStatus
    priority: ComplaintPriority
    department_id: Optional[int] = None
    assigned_to_id: Optional[int] = None
    created_by_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    department: Optional[DepartmentOut] = None
    assignee: Optional[UserOut] = None
    creator: Optional[UserOut] = None

    model_config = {"from_attributes": True}


class ComplaintListResponse(BaseModel):
    items: list[ComplaintOut]
    total: int
    page: int
    page_size: int
    total_pages: int
