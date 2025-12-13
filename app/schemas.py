from pydantic import BaseModel
from typing import Optional, List, Dict

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    result: dict | str

class SearchRequest(BaseModel):
    query: str

class ChatRequest(BaseModel):
    message: str
    user_id: str  # Unique identifier for the user
    chat_id: Optional[str] = None  # Unique identifier for the chat session
    timestamp: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    jobs: List[Dict] = []
    requirements_complete: bool = False  # Whether we have all user info

class UserProfile(BaseModel):
    user_id: str
    location: Optional[str] = None
    skills: Optional[List[str]] = None
    job_preferences: Optional[str] = None  # Type of job they want
    career_goals: Optional[str] = None
    experience_level: Optional[str] = None
    requirements_complete: bool = False

class SignupRequest(BaseModel):
    user_id: str

class LoginRequest(BaseModel):
    user_id: str

class AuthResponse(BaseModel):
    user_id: str
    created: bool
