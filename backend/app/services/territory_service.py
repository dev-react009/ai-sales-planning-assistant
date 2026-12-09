from app.database import get_connection


async def get_accounts_by_territory(env, territory_name: str):
    async with get_connection(env) as conn:
        rows = await conn.fetch(
            """
            SELECT
                a.id,
                a.name,
                a.industry,
                a.segment,
                a.annual_revenue,
                t.name AS territory,
                sr.name AS assigned_rep
            FROM accounts a
            JOIN territories t
                ON a.territory_id = t.id
            LEFT JOIN sales_reps sr
                ON a.assigned_rep_id = sr.id
            WHERE LOWER(t.name) = LOWER($1)
            ORDER BY a.name;
            """,
            territory_name,
        )

        return [
            {
                "id": row["id"],
                "name": row["name"],
                "industry": row["industry"],
                "segment": row["segment"],
                "annual_revenue": (
                    float(row["annual_revenue"])
                    if row["annual_revenue"] is not None
                    else None
                ),
                "territory": row["territory"],
                "assigned_rep": row["assigned_rep"],
            }
            for row in rows
        ]
