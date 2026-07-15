from __future__ import annotations

import asyncio
import logging
import sys
from getpass import getpass

from app.infrastructure.database.session import db_manager
from app.infrastructure.security.password import hash_password
from app.domain.models.sqlalchemy_models import User

logger = logging.getLogger(__name__)


async def create_super_admin() -> None:
    email = input("Super admin email: ").strip()
    if not email:
        print("Email is required")
        sys.exit(1)

    password = getpass("Password: ")
    if len(password) < 12:
        print("Password must be at least 12 characters")
        sys.exit(1)

    confirm = getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match")
        sys.exit(1)

    full_name = input("Full name: ").strip() or "Super Admin"

    await db_manager.init_db()

    async with db_manager.session() as session:
        from sqlalchemy import select

        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalars().first():
            print(f"User with email '{email}' already exists")
            await db_manager.close()
            sys.exit(1)

        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role="super_admin",
            is_super_admin=True,
            is_active=True,
            email_verified=True,
        )
        session.add(user)

    print(f"Super admin created: {email}")
    await db_manager.close()


if __name__ == "__main__":
    asyncio.run(create_super_admin())
