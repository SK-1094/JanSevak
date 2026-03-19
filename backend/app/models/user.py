import enum
from sqlalchemy import Column, Integer, String, Enum as SAEnum, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    OFFICER = "officer"
    CITIZEN = "citizen"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), nullable=False, default=UserRole.CITIZEN)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    complaints_filed = relationship(
        "Complaint", foreign_keys="Complaint.created_by_id", back_populates="creator"
    )
    complaints_assigned = relationship(
        "Complaint", foreign_keys="Complaint.assigned_to_id", back_populates="assignee"
    )
    notifications = relationship("Notification", back_populates="user")
    activity_logs = relationship("ActivityLog", back_populates="user")
