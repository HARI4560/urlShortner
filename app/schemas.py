from datetime import datetime

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field

# Request schemas
class ShortenRequest(BaseModel):
    """Payload accepted by POST /shorten."""

    url: AnyHttpUrl = Field(
        ...,
        description="The original long URL to be shortened.",
        examples=["https://www.example.com/some/very/long/path?query=value"],
    )


# Response schemas
class ShortenResponse(BaseModel):
    """Response returned after successfully creating a short URL."""

    short_url: str = Field(
        description="The fully-qualified shortened URL ready to share.",
        examples=["http://localhost:8000/aB3xZ1"],
    )
    short_code: str = Field(
        description="The 6-character code component of the short URL.",
        examples=["aB3xZ1"],
    )
    original_url: str = Field(
        description="The original long URL that was shortened.",
    )

    model_config = ConfigDict(from_attributes=True)


class URLInfoResponse(BaseModel):
    """Detailed metadata about a short URL (used by GET /info/{short_code})."""

    short_code: str
    short_url: str
    original_url: str
    click_count: int = Field(description="Number of times the short link was accessed.")
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    """Standard error envelope returned on 4xx/5xx responses."""
    detail: str
