from fastapi import APIRouter, Depends

from crox.authz.dependencies import require_moderator
from crox.users.models import User

router = APIRouter(prefix="/moderation", tags=["moderation"])


@router.get("/ping")
def moderation_ping(_: User = Depends(require_moderator)) -> dict[str, str]:
    return {"status": "moderator-ok"}
