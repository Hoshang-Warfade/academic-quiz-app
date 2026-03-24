print("ADMIN ROUTES LOADED")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import get_settings
from app.database import connect_db, close_db
from app.routes import (
    auth, users, quizzes, questions,
    attempts, results, leaderboard, admin
)

settings = get_settings()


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
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


#  INCLUDE ROUTERS (AFTER app creation)
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(quizzes.router, prefix="/quizzes", tags=["Quizzes"])
app.include_router(questions.router, prefix="/questions", tags=["Questions"])
app.include_router(attempts.router, prefix="/attempts", tags=["Attempts"])
app.include_router(results.router, prefix="/results", tags=["Results"])
app.include_router(leaderboard.router, tags=["Leaderboard"])

# IMPORTANT: Admin routes
app.include_router(admin.router, prefix="/admin", tags=["Admin"])


@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Quiz API is running"}