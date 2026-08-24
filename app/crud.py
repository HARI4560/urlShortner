from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import URL
from app.utils import generate_short_code

# Maximum attempts before giving up on finding a unique short code.
_MAX_RETRIES = 5


async def get_url_by_short_code(db: AsyncSession, short_code: str) -> URL | None:
    """
    Retrieve a URL record by its short code.

    Args:
        db: Active async database session.
        short_code: The 6-character identifier to look up.

    Returns:
        The matching URL ORM object, or None if not found.
    """
    result = await db.execute(
        select(URL).where(URL.short_code == short_code)
    )
    return result.scalar_one_or_none()


async def create_short_url(db: AsyncSession, original_url: str) -> URL:
    """
    Persist a new short URL mapping, generating a collision-safe short code.

    Args:
        db: Active async database session.
        original_url: The long URL supplied by the client.

    Returns:
        The newly created URL ORM object (with id and created_at populated).

    Raises:
        RuntimeError: If a unique short code cannot be generated after all retries.
    """
    for attempt in range(1, _MAX_RETRIES + 1):
        code = generate_short_code()

        # Check for collision
        existing = await get_url_by_short_code(db, code)
        if existing is not None:
            continue  # Retry with a different code

        url_record = URL(short_code=code, original_url=original_url)
        db.add(url_record)
        await db.commit()
        await db.refresh(url_record)
        return url_record

    raise RuntimeError(
        f"Failed to generate a unique short code after {_MAX_RETRIES} attempts."
    )


async def increment_click_count(db: AsyncSession, short_code: str) -> None:
    """
    Atomically increment the click counter for a short URL.
    """
    await db.execute(
        update(URL)
        .where(URL.short_code == short_code)
        .values(click_count=URL.click_count + 1)
    )
    await db.commit()
