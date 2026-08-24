from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import Base, engine
from app.routers import urls

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Create all database tables on startup.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    
    await engine.dispose()

app = FastAPI(
    title="URL Shortener API",
    description=(
        "A simple, production-ready URL shortener built with **FastAPI** and **PostgreSQL**.\n\n"
        "## Endpoints\n"
        "- `POST /shorten` — shorten a long URL\n"
        "- `GET /{short_code}` — redirect to the original URL\n"
        "- `GET /info/{short_code}` — view metadata & click count\n"
        "- `GET /health` — service health check\n"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


# Health check endpoint
@app.get(
    "/health",
    tags=["Health"],
    summary="Health check",
    description="Returns a 200 OK when the service is running.",
)
async def health_check() -> dict[str, str]:
    """Simple liveness probe — useful for container orchestration."""
    return {"status": "ok"}

# Register routers
app.include_router(urls.router)