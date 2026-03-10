
import asyncio
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import AsyncSessionLocal
from table_models.users import User, UserRole
from table_models.tasks import Task, TaskPriority, TaskStatus, TaskHealth
from auth.password import hash_password
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

async def seed_data():
    async with AsyncSessionLocal() as session:
        # Clear existing data
        await session.execute(text("TRUNCATE TABLE tasks, users CASCADE;"))
        await session.commit()
        print("🧹 Existing data cleared.")

        # 1. Create Leadership Users
        leadership_data = [
            {"full_name": "Saran", "username": "saran", "role": UserRole.LEADERSHIP, "team": "cross-team", "telegram_id": 1952503403},
            {"full_name": "Akash KS", "username": "akash", "role": UserRole.LEADERSHIP, "team": "Akash", "telegram_id": 987654321},
            {"full_name": "Dinakaran", "username": "dina", "role": UserRole.LEADERSHIP, "team": "Dina", "telegram_id": 1872261349},
        ]
        
        users_map = {}
        for data in leadership_data:
            user = User(
                id=uuid.uuid4(),
                full_name=data["full_name"],
                username=data["username"],
                hashed_password=hash_password("Saran@123"), # Default password for all leadership
                role=data["role"],
                team=data["team"],
                telegram_user_id=data["telegram_id"],
                is_active=True
            )
            session.add(user)
            users_map[data["full_name"]] = user

        # 2. Create Project Manager / Assignee Users
        # Based on user's specific categorization
        pm_data = [
            # Dina's Project Managers
            {"full_name": "Vikesh", "username": "vikesh", "team": "Dina", "telegram_id": 444444444},
            {"full_name": "Abinash", "username": "abinash", "team": "Dina", "telegram_id": 111111111},
            {"full_name": "Venilla", "username": "venilla", "team": "Dina", "telegram_id": 222222222},
            {"full_name": "Ashikha", "username": "ashikha", "team": "Dina", "telegram_id": 777777777},
            
            # Akash's Project Managers
            {"full_name": "Suganya", "username": "suganya", "team": "Akash", "telegram_id": 666666666},
            {"full_name": "Deeshik", "username": "deeshik", "team": "Akash", "telegram_id": 101010101},
            {"full_name": "Dharun", "username": "dharun", "team": "Akash", "telegram_id": 333333333},
            {"full_name": "Ibrahim", "username": "ibrahim", "team": "Akash", "telegram_id": 202020202},
        ]

        for data in pm_data:
            user = User(
                id=uuid.uuid4(),
                full_name=data["full_name"],
                username=data["username"],
                hashed_password=hash_password("User@123"),
                role=UserRole.PROJECT_MANAGER, # New role
                team=data["team"],
                telegram_user_id=data["telegram_id"],
                is_active=True
            )
            session.add(user)
            users_map[data["full_name"]] = user
        
        await session.commit()
        print("✅ Users created.")

        # 3. Create sample tasks from screenshot
        tasks_data = [
            {
                "title": "Prepare Synnect proposal",
                "by": "Saran",
                "to": "Abinash",
                "priority": TaskPriority.HIGH,
                "project": "Synnect",
                "status": TaskStatus.WIP,
                "date": datetime.now(timezone.utc) - timedelta(days=1),
                "due": datetime.now(timezone.utc) + timedelta(days=2)
            },
            {
                "title": "Database schema review",
                "by": "Akash KS",
                "to": "Venilla",
                "priority": TaskPriority.HIGH,
                "project": "CloudApp",
                "status": TaskStatus.COMPLETED,
                "date": datetime.now(timezone.utc) - timedelta(days=3),
                "due": datetime.now(timezone.utc) - timedelta(days=1)
            },
            {
                "title": "Fix login bug on mobile",
                "by": "Saran",
                "to": "Dharun",
                "priority": TaskPriority.HIGH,
                "project": "MobileApp",
                "status": TaskStatus.BLOCKED,
                "date": datetime.now(timezone.utc),
                "due": datetime.now(timezone.utc) + timedelta(days=1)
            },
            {
                "title": "UI wireframes for dashboard",
                "by": "Dinakaran",
                "to": "Vikesh",
                "priority": TaskPriority.MEDIUM,
                "project": "Internal",
                "status": TaskStatus.PENDING,
                "date": datetime.now(timezone.utc) - timedelta(days=2),
                "due": datetime.now(timezone.utc) + timedelta(days=4)
            },
            {
                "title": "Weekly status report",
                "by": "Dinakaran",
                "to": "Suganya",
                "priority": TaskPriority.LOW,
                "project": "Internal",
                "status": TaskStatus.PENDING,
                "date": datetime.now(timezone.utc),
                "due": datetime.now(timezone.utc)
            },
        ]

        for idx, t in enumerate(tasks_data):
            task = Task(
                id=uuid.uuid4(),
                task_id_display=idx + 1,
                task_title=t["title"],
                assigned_by=users_map[t["by"]].id,
                assigned_to=users_map[t["to"]].id,
                priority=t["priority"],
                account_name=t["project"],
                status=t["status"],
                date_assigned=t["date"],
                deadline=t["due"].date(),
                team=users_map[t["to"]].team,
                created_by_bot=False,
                review_required=False
            )
            # Compute health using the model's method
            task.task_health = task.compute_health()
                
            session.add(task)
        
        await session.commit()
        print("✅ Tasks seeded.")

if __name__ == "__main__":
    asyncio.run(seed_data())
