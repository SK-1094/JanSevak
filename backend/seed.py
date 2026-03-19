"""
Seed script to populate the database with initial dummy data.
Run from backend/: python seed.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.department import Department
from app.models.complaint import Complaint, ComplaintStatus, ComplaintPriority
from app.db.init_db import init_db

DEPARTMENTS = [
    {"name": "Water Supply", "description": "Handles water supply and distribution issues"},
    {"name": "Road Infrastructure", "description": "Road maintenance, potholes, construction"},
    {"name": "Electricity", "description": "Power outages, faulty wiring, meter issues"},
    {"name": "Sanitation & Waste", "description": "Garbage collection and sewage management"},
    {"name": "Public Health", "description": "Health clinics, hygiene, disease prevention"},
    {"name": "Education", "description": "Schools, teachers, educational resources"},
    {"name": "Police & Security", "description": "Law enforcement and public safety"},
    {"name": "Municipal Administration", "description": "General civic and administrative issues"},
    {"name": "Parks & Recreation", "description": "Parks, playgrounds, and public spaces"},
    {"name": "Taxation & Revenue", "description": "Property tax, billing, and revenue queries"},
]

USERS = [
    {
        "name": "Admin Kumar",
        "email": "admin@jansevak.gov",
        "password": "Admin@123",
        "role": UserRole.ADMIN,
    },
    {
        "name": "Officer Sharma",
        "email": "officer@jansevak.gov",
        "password": "Officer@123",
        "role": UserRole.OFFICER,
    },
    {
        "name": "Officer Patel",
        "email": "officer2@jansevak.gov",
        "password": "Officer@123",
        "role": UserRole.OFFICER,
    },
    {
        "name": "Ramesh Citizen",
        "email": "ramesh@example.com",
        "password": "Citizen@123",
        "role": UserRole.CITIZEN,
    },
    {
        "name": "Priya Singh",
        "email": "priya@example.com",
        "password": "Citizen@123",
        "role": UserRole.CITIZEN,
    },
]


async def seed():
    await init_db()

    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as db:
        # Seed departments
        dept_objs = []
        for d in DEPARTMENTS:
            from sqlalchemy import select
            result = await db.execute(
                select(Department).where(Department.name == d["name"])
            )
            existing = result.scalar_one_or_none()
            if not existing:
                dept = Department(**d)
                db.add(dept)
                dept_objs.append(dept)
        await db.flush()

        # Fetch all departments
        from sqlalchemy import select
        all_depts = (await db.execute(select(Department))).scalars().all()
        dept_map = {d.name: d for d in all_depts}

        # Seed users
        user_objs = []
        for u in USERS:
            result = await db.execute(select(User).where(User.email == u["email"]))
            existing = result.scalar_one_or_none()
            if not existing:
                user = User(
                    name=u["name"],
                    email=u["email"],
                    password_hash=hash_password(u["password"]),
                    role=u["role"],
                )
                db.add(user)
                user_objs.append(user)
        await db.flush()

        all_users = (await db.execute(select(User))).scalars().all()
        citizen_users = [u for u in all_users if u.role == UserRole.CITIZEN]
        officer_users = [u for u in all_users if u.role == UserRole.OFFICER]

        # Seed complaints
        complaints_data = [
            {
                "title": "No water supply for 3 days",
                "description": "Our locality (Sector 12) has not received water supply for the past 3 days. Residents are severely affected and need immediate attention.",
                "status": ComplaintStatus.PENDING,
                "priority": ComplaintPriority.HIGH,
                "department": "Water Supply",
            },
            {
                "title": "Large pothole on MG Road",
                "description": "There is a dangerously large pothole near the MG Road junction that has caused multiple bike accidents. Needs urgent repair.",
                "status": ComplaintStatus.IN_PROGRESS,
                "priority": ComplaintPriority.HIGH,
                "department": "Road Infrastructure",
            },
            {
                "title": "Street lights not working",
                "description": "The street lights on Park Avenue have been malfunctioning for a week. The area becomes very dark at night causing safety concerns.",
                "status": ComplaintStatus.IN_PROGRESS,
                "priority": ComplaintPriority.MEDIUM,
                "department": "Electricity",
            },
            {
                "title": "Garbage not collected for 10 days",
                "description": "Garbage has not been collected from Ward 7 for over 10 days. The accumulated waste is causing health hazards and foul smell.",
                "status": ComplaintStatus.PENDING,
                "priority": ComplaintPriority.HIGH,
                "department": "Sanitation & Waste",
            },
            {
                "title": "Broken playground equipment",
                "description": "The swings and slides in the Central Park playground are broken and pose a safety risk to children.",
                "status": ComplaintStatus.RESOLVED,
                "priority": ComplaintPriority.LOW,
                "department": "Parks & Recreation",
            },
            {
                "title": "Primary school lacks teachers",
                "description": "Government Primary School No. 5 has been running without 3 teachers for the past month. Students are severely impacted.",
                "status": ComplaintStatus.PENDING,
                "priority": ComplaintPriority.MEDIUM,
                "department": "Education",
            },
            {
                "title": "Sewage overflow on main street",
                "description": "Sewage is overflowing near the market area. This is a serious public health concern.",
                "status": ComplaintStatus.IN_PROGRESS,
                "priority": ComplaintPriority.HIGH,
                "department": "Sanitation & Waste",
            },
            {
                "title": "Frequent power outages",
                "description": "Our colony experiences 4-5 power cuts daily, each lasting 2-3 hours. This is severely affecting work from home and businesses.",
                "status": ComplaintStatus.CLOSED,
                "priority": ComplaintPriority.MEDIUM,
                "department": "Electricity",
            },
        ]

        for i, comp_data in enumerate(complaints_data):
            dept = dept_map.get(comp_data["department"])
            creator = citizen_users[i % len(citizen_users)] if citizen_users else all_users[0]
            officer = officer_users[i % len(officer_users)] if officer_users else None

            complaint = Complaint(
                title=comp_data["title"],
                description=comp_data["description"],
                status=comp_data["status"],
                priority=comp_data["priority"],
                department_id=dept.id if dept else None,
                created_by_id=creator.id,
                assigned_to_id=officer.id if officer and comp_data["status"] != ComplaintStatus.PENDING else None,
            )
            db.add(complaint)

        await db.commit()
        print("✅ Seed data inserted successfully!")
        print("\n📋 Test Accounts:")
        print("  Admin:   admin@jansevak.gov / Admin@123")
        print("  Officer: officer@jansevak.gov / Officer@123")
        print("  Citizen: ramesh@example.com / Citizen@123")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
