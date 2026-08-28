from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import require_permission
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.issues.schemas import IssueResponse
from crox.issues.service import IssueService

router = APIRouter(prefix="/issues", tags=["issues"])


@router.get("", response_model=list[IssueResponse])
def list_issues(
    _: ActorContext = Depends(require_permission(AuthzFeature.ISSUE, AuthzAction.VIEW)),
    db: Session = Depends(get_db),
):
    return IssueService(db).list_published()


@router.get("/{slug}", response_model=IssueResponse)
def get_issue(
    slug: str,
    _: ActorContext = Depends(require_permission(AuthzFeature.ISSUE, AuthzAction.VIEW)),
    db: Session = Depends(get_db),
):
    return IssueService(db).get_by_slug(slug)
