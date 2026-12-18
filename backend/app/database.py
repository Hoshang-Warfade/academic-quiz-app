from motor.motor_asyncio import AsyncIOMotorClient
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional
import certifi
from urllib.parse import urlsplit
from app.config import get_settings
 
settings = get_settings()
 
client: Optional[AsyncIOMotorClient] = None
db: Optional[AsyncIOMotorDatabase] = None
 
 
async def connect_db():
    """Connect to MongoDB on startup."""
    global client, db
    options = {"tls": True, "tlsCAFile": certifi.where()}
    if settings.MONGODB_LOCAL:
        url = urlsplit(settings.MONGODB_URL)
        if (url.scheme != "mongodb" or url.hostname not in {"localhost", "127.0.0.1", "::1", "mongo"}
                or url.query or url.username or "," in url.netloc):
            raise ValueError("Local MongoDB mode requires a single local host without URI options")
        options = {"tls": False, "directConnection": True}
    client = AsyncIOMotorClient(settings.MONGODB_URL, serverSelectionTimeoutMS=30000, **options)
    db = client.quizdb
 
    # Create indexes
    await create_indexes()
 
    print("Connected to MongoDB")
 
 
async def close_db():
    """Close MongoDB connection on shutdown."""
    global client
    if client:
        client.close()
        print("MongoDB connection closed")
 
 
async def create_indexes():
    """Create database indexes for performance."""
    database = get_db()

    # Users - unique email
    await database.users.create_index("email", unique=True)
 
    # Quizzes - by creator
    await database.quizzes.create_index("created_by")
 
    # Questions - by quiz
    await database.questions.create_index("quiz_id")
 
    # Attempts - compound index for student+quiz
    await database.attempts.create_index([("student_id", 1), ("quiz_id", 1)])
 
    await database.attempts.create_index(
        [("student_id", 1), ("quiz_id", 1)], name="one_active_attempt",
        unique=True, partialFilterExpression={"status": "in_progress"},
    )

    # Results - by student and one result per attempt
    await database.results.create_index("student_id")
 
    await database.results.create_index(
        "attempt_id", name="one_result_per_attempt", unique=True,
        partialFilterExpression={"attempt_id": {"$type": "string"}},
    )

    # Votes - unique vote per student per question
    await database.votes.create_index(
        [("question_id", 1), ("student_id", 1)],
        unique=True
    )
 
    # Notifications - automatically expire after 1 day (86400 seconds)
    await database.notifications.create_index("created_at", expireAfterSeconds=86400)
    
def get_db() -> AsyncIOMotorDatabase:
    """Get database instance."""
    if db is None:
        raise RuntimeError("Database is not initialized")
    return db
