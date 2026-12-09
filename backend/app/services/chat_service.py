import json
import uuid

from app.database import get_connection


async def init_chat_tables(env):
    async with get_connection(env) as conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_conversations (
                id TEXT PRIMARY KEY,
                title TEXT DEFAULT 'New Chat',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT,
                role VARCHAR(20) NOT NULL,
                content TEXT NOT NULL,
                route VARCHAR(50),
                sources JSONB DEFAULT '[]'::jsonb,
                tools_used JSONB DEFAULT '[]'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );

            ALTER TABLE chat_messages ADD COLUMN IF NOT EXISTS conversation_id TEXT;
            """
        )


async def get_conversations(env, limit: int = 30):
    await init_chat_tables(env)
    async with get_connection(env) as conn:
        rows = await conn.fetch(
            """
            SELECT id, title, created_at, updated_at
            FROM chat_conversations
            ORDER BY updated_at DESC
            LIMIT $1;
            """,
            limit,
        )
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
            }
            for row in rows
        ]


async def create_conversation(
    env, title: str = "New Chat", conversation_id: str | None = None
):
    await init_chat_tables(env)
    conv_id = conversation_id or str(uuid.uuid4())
    async with get_connection(env) as conn:
        await conn.execute(
            """
            INSERT INTO chat_conversations (id, title, created_at, updated_at)
            VALUES ($1, $2, NOW(), NOW())
            ON CONFLICT (id) DO UPDATE SET updated_at = NOW();
            """,
            conv_id,
            title,
        )
    return conv_id


async def get_chat_messages(env, conversation_id: str | None = None, limit: int = 100):
    await init_chat_tables(env)
    async with get_connection(env) as conn:
        if conversation_id:
            rows = await conn.fetch(
                """
                SELECT id, role, content, route, sources, tools_used, created_at, conversation_id
                FROM chat_messages
                WHERE conversation_id = $1
                ORDER BY created_at ASC
                LIMIT $2;
                """,
                conversation_id,
                limit,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT id, role, content, route, sources, tools_used, created_at, conversation_id
                FROM chat_messages
                WHERE conversation_id = (
                    SELECT id FROM chat_conversations ORDER BY updated_at DESC LIMIT 1
                ) OR conversation_id IS NULL
                ORDER BY created_at ASC
                LIMIT $1;
                """,
                limit,
            )

        return [
            {
                "id": row["id"],
                "role": row["role"],
                "content": row["content"],
                "route": row["route"],
                "sources": (
                    row["sources"]
                    if isinstance(row["sources"], list)
                    else (json.loads(row["sources"]) if row["sources"] else [])
                ),
                "tools_used": (
                    row["tools_used"]
                    if isinstance(row["tools_used"], list)
                    else (json.loads(row["tools_used"]) if row["tools_used"] else [])
                ),
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "conversation_id": row["conversation_id"],
            }
            for row in rows
        ]


async def save_chat_message(
    env,
    role: str,
    content: str,
    conversation_id: str | None = None,
    route: str | None = None,
    sources: list[str] | None = None,
    tools_used: list[str] | None = None,
    message_id: str | None = None,
):
    await init_chat_tables(env)
    msg_id = message_id or str(uuid.uuid4())
    sources_json = json.dumps(sources or [])
    tools_json = json.dumps(tools_used or [])

    async with get_connection(env) as conn:
        await conn.execute(
            """
            INSERT INTO chat_messages (id, conversation_id, role, content, route, sources, tools_used)
            VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb)
            ON CONFLICT (id) DO UPDATE SET
                content = EXCLUDED.content,
                route = EXCLUDED.route,
                sources = EXCLUDED.sources,
                tools_used = EXCLUDED.tools_used;
            """,
            msg_id,
            conversation_id,
            role,
            content,
            route,
            sources_json,
            tools_json,
        )
        if conversation_id:
            await conn.execute(
                """
                UPDATE chat_conversations SET updated_at = NOW() WHERE id = $1;
                """,
                conversation_id,
            )
    return msg_id


async def delete_conversation(env, conversation_id: str):
    await init_chat_tables(env)
    async with get_connection(env) as conn:
        await conn.execute(
            "DELETE FROM chat_messages WHERE conversation_id = $1;",
            conversation_id,
        )
        await conn.execute(
            "DELETE FROM chat_conversations WHERE id = $1;",
            conversation_id,
        )


async def clear_chat_messages(env, conversation_id: str | None = None):
    await init_chat_tables(env)
    async with get_connection(env) as conn:
        if conversation_id:
            await conn.execute(
                "DELETE FROM chat_messages WHERE conversation_id = $1;",
                conversation_id,
            )
            await conn.execute(
                "DELETE FROM chat_conversations WHERE id = $1;",
                conversation_id,
            )
        else:
            await conn.execute("DELETE FROM chat_messages;")
            await conn.execute("DELETE FROM chat_conversations;")
