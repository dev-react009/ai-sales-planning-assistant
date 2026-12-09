from app.database import get_connection


async def get_sales_reps(env):
    async with get_connection(env) as conn:
        rows = await conn.fetch(
            """
            SELECT id, name, email, quota, achieved, territory_id
            FROM sales_reps
            ORDER BY id;
            """
        )

        return [
            {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "quota": float(row["quota"]),
                "achieved": float(row["achieved"]),
                "territory_id": row["territory_id"],
            }
            for row in rows
        ]
