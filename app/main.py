from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.catalog.router import router as catalog_router
from app.catalog.service import CardNotFoundError
from app.database import create_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    create_db()
    yield


app = FastAPI(
    title="Yu-Gi-Oh! Card Database API",
    description="Yu-Gi-Oh! card search API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(catalog_router)


@app.exception_handler(CardNotFoundError)
def handle_card_not_found(request: Request, exc: CardNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Yu-Gi-Oh! API is running"}
