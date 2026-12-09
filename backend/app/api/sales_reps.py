from fastapi import APIRouter, Request

from app.services.sales_reps import get_sales_reps

router = APIRouter(prefix="/api/sales-reps", tags=["sales-reps"])


@router.get("/")
async def list_sales_reps(request: Request):
    env = request.scope["env"]
    return await get_sales_reps(env)
