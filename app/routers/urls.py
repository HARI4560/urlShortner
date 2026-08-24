from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.config import settings
from app.database import get_db
from app.schemas import ErrorResponse, ShortenRequest, ShortenResponse, URLInfoResponse

router = APIRouter(tags=["URLs"])

@router.post(
    "/shorten",
    response_model=ShortenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Shorten a URL",
    description=(
        "Accepts a long URL and returns a shortened version. "
        "The short code is a 6-character base-62 random string."
    ),
    responses={
        422: {"model": ErrorResponse, "description": "Validation error — invalid URL format."},
    },
)
async def shorten_url(
    payload: ShortenRequest,
    db: AsyncSession = Depends(get_db),
) -> ShortenResponse:
    """
    Create a new short URL mapping.

    - **url**: A valid HTTP or HTTPS URL to shorten.

    Returns a ``short_url`` (fully-qualified) and the individual ``short_code``.
    """
    original_url = str(payload.url)
    url_record = await crud.create_short_url(db, original_url)

    short_url = f"{settings.BASE_URL}/{url_record.short_code}"

    return ShortenResponse(
        short_url=short_url,
        short_code=url_record.short_code,
        original_url=url_record.original_url,
    )

@router.get(
    "/{short_code}",
    summary="Redirect to original URL",
    description=(
        "Looks up the original URL for the given short code and issues a "
        "307 Temporary Redirect. Increments the click counter atomically."
    ),
    response_class=RedirectResponse,
    responses={
        307: {"description": "Redirect to the original URL."},
        404: {"model": ErrorResponse, "description": "Short code not found."},
    },
)
async def redirect_to_original(
    short_code: str,
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """
    Redirect the client to the original long URL.

    - **short_code**: The 6-character identifier from the short link.
    """
    url_record = await crud.get_url_by_short_code(db, short_code)

    if url_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Short code '{short_code}' not found.",
        )

    # Increment click counter without blocking the redirect
    await crud.increment_click_count(db, short_code)

    return RedirectResponse(
        url=url_record.original_url,
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )


@router.get(
    "/info/{short_code}",
    response_model=URLInfoResponse,
    summary="Get URL metadata",
    description="Returns metadata about a short URL including click count and creation timestamp.",
    responses={
        404: {"model": ErrorResponse, "description": "Short code not found."},
    },
)
async def get_url_info(
    short_code: str,
    db: AsyncSession = Depends(get_db),
) -> URLInfoResponse:
    """
    Retrieve metadata for a short URL without triggering a redirect.

    - **short_code**: The 6-character identifier to look up.
    """
    url_record = await crud.get_url_by_short_code(db, short_code)

    if url_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Short code '{short_code}' not found.",
        )

    short_url = f"{settings.BASE_URL}/{url_record.short_code}"

    return URLInfoResponse(
        short_code=url_record.short_code,
        short_url=short_url,
        original_url=url_record.original_url,
        click_count=url_record.click_count,
        created_at=url_record.created_at,
    )
