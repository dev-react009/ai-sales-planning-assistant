from fastapi import APIRouter, Query, Request

from app.services.account_service import get_unassigned_accounts

router = APIRouter(
    prefix="/api/accounts",
    tags=["Accounts"],
)


@router.get("/unassigned")
async def unassigned_accounts(
    request: Request,
    segment: str | None = Query(default=None),
):
    env = request.scope["env"]
    return await get_unassigned_accounts(env, segment)
