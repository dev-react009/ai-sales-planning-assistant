from contextlib import asynccontextmanager

import asyncpg


async def get_db_conn(env) -> asyncpg.Connection:
    """Create an asyncpg connection using the Cloudflare Hyperdrive binding."""
    hd = env.HYPERDRIVE
    return await asyncpg.connect(
        host=hd.host,
        port=int(hd.port),
        user=hd.user,
        password=hd.password,
        database=hd.database,
        ssl=False,
    )


@asynccontextmanager
async def get_connection(env):
    """Async context manager that opens and closes a Hyperdrive-backed connection."""
    conn = await get_db_conn(env)
    try:
        yield conn
    finally:
        await conn.close()
