from fastapi import Depends

from app.auth import require_user
from app.deps import get_store
from app.errors import ApiError
from app.store import PlanRow, Store


def owned_plan(plan_id: str, user_id: str = Depends(require_user),
               store: Store = Depends(get_store)) -> PlanRow:
    row = store.get_plan(plan_id)
    if row is None:
        raise ApiError(404, "NOT_FOUND", "Plan not found.")
    if row.owner_id != user_id:
        raise ApiError(403, "FORBIDDEN", "This plan belongs to another account.")
    return row
