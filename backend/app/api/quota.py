from fastapi import APIRouter, Query, Request

from app.services.quota_service import get_reps_below_quota

router = APIRouter(prefix="/api/quota", tags=["quota"])


@router.get("/below")
async def reps_below_quota(
    request: Request,
    threshold: float = Query(default=70.0, gt=0, le=100),
):
    env = request.scope["env"]
    return await get_reps_below_quota(env, threshold)
