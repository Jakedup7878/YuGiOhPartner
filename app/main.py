from fastapi import FastAPI

from app.database import create_db
from app.routes.cards import router as cards_router

app = FastAPI(
    title="Yu-Gi-Oh! Card Database API",
    description="Yu-Gi-Oh! card search API",
    version="1.0.0"
)


@app.on_event("startup")
def startup():
    create_db()


app.include_router(cards_router)


@app.get("/")
def root():
    return {"message": "Yu-Gi-Oh! API is running"}