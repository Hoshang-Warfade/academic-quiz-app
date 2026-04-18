from fastapi import FastAPI, Request
from starlette.responses import Response
from contextlib import asynccontextmanager

from app.config import get_settings
from app.database import connect_db, close_db
from app.routes import (
    auth, users, quizzes, questions,
    attempts, results, leaderboard, admin, notifications, disputes
)

settings = get_settings()
allowed_origins = settings.get_allowed_origins()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events for startup and shutdown."""
    await connect_db()
    yield
    await close_db()


#  CREATE APP FIRST
app = FastAPI(
    title="Quiz API",
    description="Academic Quiz Web Application API",
    version="1.0.0",
    lifespan=lifespan
)


#  CORS
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", 
        "http://localhost:5174", 
        "http://127.0.0.1:5173", 
        "http://127.0.0.1:5174",
        "http://0.0.0.0:5173",
        "http://0.0.0.0:5174",
        "https://academic-quiz-app-z87r.onrender.com"
    ] + allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


#  INCLUDE ROUTERS (AFTER app creation)
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(quizzes.router)
app.include_router(questions.router, prefix="/questions", tags=["Questions"])
app.include_router(attempts.router, prefix="/attempts", tags=["Attempts"])
app.include_router(results.router, prefix="/results", tags=["Results"])
app.include_router(leaderboard.router, tags=["Leaderboard"])
app.include_router(notifications.router, tags=["Notifications"])
app.include_router(disputes.router, prefix="/disputes", tags=["Disputes"])

# IMPORTANT: Admin routes
app.include_router(admin.router, prefix="/admin", tags=["Admin"])


@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Quiz API is running"}