import asyncio

from app.infrastructure.database.session import db_manager


async def init() -> None:
    await db_manager.init_db()
    print("Database initialized successfully")
    await db_manager.close()


if __name__ == "__main__":
    asyncio.run(init())
