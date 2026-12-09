from app.database import get_connection


async def get_reps_below_quota(env, threshold: float = 70.0):
    async with get_connection(env) as conn:
        rows = await conn.fetch(
            """
            SELECT id, name, email, quota, achieved, territory_id
            FROM sales_reps
            WHERE quota > 0
              AND (achieved / quota * 100) < $1
            ORDER BY (achieved / quota * 100) ASC;
            """,
            threshold,
        )

        return [
            {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "quota": float(row["quota"]),
                "achieved": float(row["achieved"]),
                "territory_id": row["territory_id"],
                "attainment": round(
                    (float(row["achieved"]) / float(row["quota"])) * 100,
                    2,
                ),
            }
            for row in rows
        ]
