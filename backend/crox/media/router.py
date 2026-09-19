from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from crox.core.database import get_db
from crox.issues.service import IssueService
from crox.storage import StorageConfigurationError, StorageSigner

router = APIRouter(prefix="/media", tags=["media"])


def get_storage_signer(request: Request) -> StorageSigner:
    return request.app.state.storage_signer


@router.get("/public/issues/{slug}/primary-image")
def redirect_public_issue_primary_image(
    slug: str,
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> RedirectResponse:
    attachment = IssueService(db).get_public_primary_image(slug)
    return _redirect_to_storage(
        storage_signer=storage_signer,
        storage_key=attachment.storage_key,
    )


@router.get("/public/evidence/{attachment_id}")
def redirect_public_evidence(
    attachment_id: str,
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> RedirectResponse:
    attachment = IssueService(db).get_public_evidence(attachment_id)
    return _redirect_to_storage(
        storage_signer=storage_signer,
        storage_key=attachment.storage_key,
    )


def _redirect_to_storage(
    *,
    storage_signer: StorageSigner,
    storage_key: str,
) -> RedirectResponse:
    try:
        download_url = storage_signer.create_download_url(
            storage_key=storage_key,
            expires_in_seconds=900,
        )
    except StorageConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Public media is not available.",
        ) from error
    return RedirectResponse(download_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
