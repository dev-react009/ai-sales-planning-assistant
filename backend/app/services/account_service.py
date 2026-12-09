from app.database import get_connection


async def get_unassigned_accounts(env, segment: str | None = None):
    async with get_connection(env) as conn:
        if segment:
            rows = await conn.fetch(
                """
                SELECT
                    id,
                    territory_id,
                    name,
                    industry,
                    segment,
                    primary_location,
                    annual_revenue
                FROM accounts
                WHERE assigned_rep_id IS NULL
                  AND segment = $1
                ORDER BY name;
                """,
                segment,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT
                    id,
                    territory_id,
                    name,
                    industry,
                    segment,
                    primary_location,
                    annual_revenue
                FROM accounts
                WHERE assigned_rep_id IS NULL
                ORDER BY name;
                """
            )

        return [
            {
                "id": row["id"],
                "territory_id": row["territory_id"],
                "name": row["name"],
                "industry": row["industry"],
                "segment": row["segment"],
                "primary_location": row["primary_location"],
                "annual_revenue": (
                    float(row["annual_revenue"])
                    if row["annual_revenue"] is not None
                    else None
                ),
            }
            for row in rows
        ]
