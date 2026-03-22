from motor.motor_asyncio import AsyncIOMotorClient
from app.config import get_settings
 
settings = get_settings()
 
client: AsyncIOMotorClient = None
db = None
 
 
async def connect_db():
    """Connect to MongoDB on startup."""
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URL)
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
    # Users - unique email
    await db.users.create_index("email", unique=True)
 
    # Quizzes - by creator
    await db.quizzes.create_index("created_by")
 
    # Questions - by quiz
    await db.questions.create_index("quiz_id")
 
    # Attempts - compound index for student+quiz
    await db.attempts.create_index([("student_id", 1), ("quiz_id", 1)])
 
    # Results - by student
    await db.results.create_index("student_id")
 
    # Votes - unique vote per student per question
    await db.votes.create_index(
        [("question_id", 1), ("student_id", 1)],
        unique=True
    )
 
 
def get_db():
    """Get database instance."""
    return db
