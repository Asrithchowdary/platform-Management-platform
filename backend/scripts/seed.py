"""Seed the database with demo users, projects and tasks.

Usage (from the backend directory):
    python -m scripts.seed

The script is idempotent: if the demo owner account already exists it exits.
"""

from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.project import Project, ProjectMember
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User

DEMO_PASSWORD = "Password123!"


def main() -> None:
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == "alice@example.com").first()
        if existing:
            print("Demo data already present, nothing to do.")
            return

        alice = User(
            username="alice",
            email="alice@example.com",
            hashed_password=hash_password(DEMO_PASSWORD),
        )
        bob = User(
            username="bob",
            email="bob@example.com",
            hashed_password=hash_password(DEMO_PASSWORD),
        )
        carol = User(
            username="carol",
            email="carol@example.com",
            hashed_password=hash_password(DEMO_PASSWORD),
        )
        db.add_all([alice, bob, carol])
        db.flush()

        redesign = Project(
            name="Website Redesign",
            description="Refresh the marketing site with a new design system.",
            owner_id=alice.id,
        )
        mobile = Project(
            name="Mobile App Launch",
            description="Ship the first public release of the mobile app.",
            owner_id=bob.id,
        )
        marketing = Project(
            name="Q4 Marketing",
            description="Campaign planning and content for the fourth quarter.",
            owner_id=alice.id,
        )
        db.add_all([redesign, mobile, marketing])
        db.flush()

        memberships = [
            ProjectMember(project_id=redesign.id, user_id=alice.id),
            ProjectMember(project_id=redesign.id, user_id=bob.id),
            ProjectMember(project_id=mobile.id, user_id=bob.id),
            ProjectMember(project_id=mobile.id, user_id=alice.id),
            ProjectMember(project_id=marketing.id, user_id=alice.id),
            ProjectMember(project_id=marketing.id, user_id=carol.id),
        ]
        db.add_all(memberships)

        now = datetime.now(timezone.utc)

        def task(project, title, description, status, priority, assignee, creator, due):
            return Task(
                project_id=project.id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                assignee_id=assignee.id if assignee else None,
                created_by=creator.id,
                due_date=due,
                completed_at=now if status == TaskStatus.completed else None,
            )

        tasks = [
            task(
                redesign,
                "Design new landing page",
                "Create high-fidelity mockups for the new landing page.",
                TaskStatus.completed,
                TaskPriority.high,
                bob,
                alice,
                now - timedelta(days=2),
            ),
            task(
                redesign,
                "Implement responsive navigation",
                "Build the responsive header and mobile menu.",
                TaskStatus.in_progress,
                TaskPriority.high,
                bob,
                alice,
                now + timedelta(days=3),
            ),
            task(
                redesign,
                "Accessibility audit",
                "Run an accessibility audit and fix critical issues.",
                TaskStatus.todo,
                TaskPriority.medium,
                alice,
                bob,
                now + timedelta(days=10),
            ),
            task(
                mobile,
                "Set up push notifications",
                "Integrate push notifications for task updates.",
                TaskStatus.in_progress,
                TaskPriority.high,
                alice,
                bob,
                now + timedelta(days=5),
            ),
            task(
                mobile,
                "App store assets",
                "Prepare screenshots and store descriptions.",
                TaskStatus.todo,
                TaskPriority.low,
                bob,
                bob,
                now + timedelta(days=12),
            ),
            task(
                marketing,
                "Draft campaign brief",
                "Write the Q4 campaign brief and share with stakeholders.",
                TaskStatus.completed,
                TaskPriority.medium,
                carol,
                alice,
                now - timedelta(days=5),
            ),
            task(
                marketing,
                "Schedule social posts",
                "Prepare and schedule the social media calendar.",
                TaskStatus.todo,
                TaskPriority.medium,
                carol,
                alice,
                now + timedelta(days=1),
            ),
        ]
        db.add_all(tasks)
        db.commit()

        print("Seed complete.")
        print("Demo accounts (password: %s):" % DEMO_PASSWORD)
        print("  alice@example.com")
        print("  bob@example.com")
        print("  carol@example.com")
    finally:
        db.close()


if __name__ == "__main__":
    main()
