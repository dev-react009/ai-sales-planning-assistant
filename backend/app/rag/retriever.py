from app.database import get_connection
from app.rag.embeddings import create_embedding


async def search_documents(
    env,
    query: str,
    limit: int = 3,
):
    query_embedding = await create_embedding(env, query)
    vector_literal = "[" + ",".join(str(x) for x in query_embedding) + "]"

    async with get_connection(env) as conn:
        rows = await conn.fetch(
            """
            SELECT
                dc.id,
                dc.document_id,
                dc.content,
                dc.chunk_index,
                d.title,
                1 - (dc.embedding <=> $1::vector) AS similarity
            FROM document_chunks dc
            JOIN documents d
                ON dc.document_id = d.id
            ORDER BY dc.embedding <=> $1::vector
            LIMIT $2;
            """,
            vector_literal,
            limit,
        )

        return [
            {
                "chunk_id": row["id"],
                "document_id": row["document_id"],
                "content": row["content"],
                "chunk_index": row["chunk_index"],
                "document": row["title"],
                "similarity": round(float(row["similarity"]), 4),
            }
            for row in rows
        ]
