from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class NotificationOut(BaseModel):
    id: int
    user_id: int
    message: str
    event_type: str
    read: bool
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ActivityLogOut(BaseModel):
    id: int
    complaint_id: int
    user_id: int
    action: str
    created_at: Optional[datetime] = None
    user: Optional[dict] = None

    model_config = {"from_attributes": True}
