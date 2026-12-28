import asyncio

import asyncpg
from sqlalchemy.engine import make_url

from src.config import settings


async def create_database() -> None:
    url = make_url(settings.DATABASE_URL)

    database_name = url.database

    connection = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port or 5432,
        database="postgres",
    )

    try:
        exists = await connection.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1",
            database_name,
        )

        if not exists:
            safe_database_name = (
                '"' + database_name.replace('"', '""') + '"'
            )

            await connection.execute(
                f"CREATE DATABASE {safe_database_name}"
            )

            print(f"Database '{database_name}' created successfully.")

        else:
            print(f"Database '{database_name}' already exists.")

    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(create_database())