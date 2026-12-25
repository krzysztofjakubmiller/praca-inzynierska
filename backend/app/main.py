import os

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import (
    accounts,
    activity,
    analysis,
    book_e8,
    briefs,
    diagnostic,
    homework,
    panel,
    panel_accounts,
    panel_ai,
    panel_templates,
    practice,
    profile,
    progress,
    roles,
    sheet_compositions,
    sheets,
    survey,
    theory,
    tutors,
    weekly,
)
from app.db import get_session

app = FastAPI(lifespan=weekly.lifespan)
app.include_router(panel.router)
app.include_router(panel_templates.router)
app.include_router(panel_ai.router)
app.include_router(panel_accounts.router)
app.include_router(activity.router)
app.include_router(briefs.router)
app.include_router(roles.router)
app.include_router(accounts.router)
app.include_router(tutors.router)
app.include_router(homework.router)
app.include_router(profile.router)
app.include_router(profile.panel_router)
app.include_router(practice.router)
app.include_router(diagnostic.router)
app.include_router(sheets.router)
app.include_router(sheets.panel_router)
app.include_router(progress.router)
app.include_router(sheet_compositions.router)
app.include_router(survey.router)
app.include_router(analysis.router)
app.include_router(theory.router)
app.include_router(weekly.router)
app.include_router(weekly.panel_router)
app.include_router(book_e8.router)

# Na serwerze frontend i API mają różne adresy, więc przeglądarka przyjmie odpowiedzi API tylko
# dla stron z tej listy. Lokalnie lista jest pusta, bo Vite przekazuje /api pod tym samym adresem.
# allow_credentials pozwala przeglądarce wysyłać do API ciasteczko sesji.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin for origin in os.environ.get("FRONTEND_ORIGINS", "").split(",") if origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def prevent_indexing(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Robots-Tag"] = "noindex"
    return response


@app.exception_handler(500)
async def server_error(request: Request, exc: Exception):
    return PlainTextResponse(
        "Internal Server Error", status_code=500, headers={"X-Robots-Tag": "noindex"}
    )


@app.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots():
    return "User-agent: *\nDisallow: /\n"


@app.get("/api/health")
def health(session: Session = Depends(get_session)):
    session.execute(text("select 1"))
    return {"status": "ok"}
