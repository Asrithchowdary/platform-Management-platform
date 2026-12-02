"""Create (or verify) the submission admin account.

Usage (from the backend directory, or through Docker Compose):
    python -m scripts.create_admin

Reads ADMIN_USERNAME / ADMIN_EMAIL / ADMIN_PASSWORD from the environment and
defaults to the credentials used for this assignment. Safe to run repeatedly.
"""

import os

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.user import User

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "asrith@gmail.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "asrith@11")


def main() -> None:
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == ADMIN_EMAIL).first():
            print(f"Account already exists: {ADMIN_EMAIL}")
            return
        db.add(
            User(
                username=ADMIN_USERNAME,
                email=ADMIN_EMAIL,
                hashed_password=hash_password(ADMIN_PASSWORD),
            )
        )
        db.commit()
        print(f"Created account: {ADMIN_EMAIL}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
