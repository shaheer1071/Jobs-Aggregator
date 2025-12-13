import os
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "job_search_db")

# Async client for FastAPI
async_client = AsyncIOMotorClient(MONGODB_URL)
async_db = async_client[DATABASE_NAME]

# Collections
jobs_collection = async_db["jobs"]
chat_history_collection = async_db["chat_history"]
user_profiles_collection = async_db["user_profiles"]

async def init_db():
    """Initialize database and create indexes"""
    await jobs_collection.create_index([("from_user", 1)])  # Index for user-specific jobs
    await jobs_collection.create_index([("job_title", "text"), ("description", "text")])
    await user_profiles_collection.create_index([("user_id", 1)], unique=True)
    print("✅ Database initialized with indexes")

async def close_db():
    """Close database connection"""
    async_client.close()
