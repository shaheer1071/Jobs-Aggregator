import os
import json
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas import QueryRequest, QueryResponse, SearchRequest, ChatRequest, ChatResponse, SignupRequest, LoginRequest, AuthResponse
from app.tools.linkedin_job_search import get_linkedin_job_details
from app.database import init_db, close_db, chat_history_collection, jobs_collection
from app.chat_agent import get_user_profile, update_user_profile, generate_conversational_response, check_requirements_complete

from dotenv import load_dotenv

load_dotenv()  

app = FastAPI()

# CORS middleware for frontend - MUST be before routes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)





# client = None
# agent_openai = None
# tools = []




# @app.on_event("startup")
# async def startup_event():
#     global client, agent_openai, tools, agent_deepseek
#     client = MultiServerMCPClient({
#         "playwright": {
#             "command": "npx",
#             "args": ["@playwright/mcp@latest"],
#             "transport": "stdio"
#         }
#     })

#     tools = await client.get_tools()

#     if not os.getenv("OPENAI_API_KEY"):
#         raise RuntimeError("Missing OPENAI_API_KEY in environment")

#     agent_openai = create_react_agent(
#         "openai:gpt-4.1-2025-04-14",
#         tools,
#         prompt=prompt_url_finder,
#         # debug=True
#     )

    
#     print("✅ Agent ready with tools:", [t.name for t in tools])


# @app.on_event("shutdown")
# async def shutdown():
#     if client:
#         pass


@app.on_event("startup")
async def startup_event():
    await init_db()

@app.on_event("shutdown")
async def shutdown_event():
    await close_db()

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "message": "Backend is running"}

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "mongodb": "connected"}

# Simplified: removed unused test and manual jobs endpoints; CORS preflight handled by middleware

async def _scrape_and_save_jobs(user_id: str, profile: dict, last_message: str = ""):
    try:
        loop = asyncio.get_event_loop()
        terms = []
        if profile.get('job_preferences'):
            terms.append(str(profile.get('job_preferences')))
        elif last_message:
            terms.append(last_message)
        loc = profile.get('location')
        if loc:
            terms.append(f"in {loc}")
        search_query = " ".join(t for t in terms if t).strip()
        job_details = await asyncio.wait_for(
            loop.run_in_executor(None, get_linkedin_job_details, search_query),
            timeout=120.0
        )
        jobs = []
        if job_details.get("jobs"):
            for job in job_details["jobs"]:
                job["from_user"] = user_id
                try:
                    await jobs_collection.insert_one(job)
                    jobs.append(job)
                except Exception as e:
                    print(f"Error saving job: {e}")
        print(f"[chat] Background scraped {len(jobs)} jobs for {user_id}")
    except asyncio.TimeoutError:
        print("[chat] Background scraping timed out")
    except Exception as e:
        print(f"[chat] Background scraping error: {e}")

@app.post("/auth/signup", response_model=AuthResponse)
async def auth_signup(request: SignupRequest):
    try:
        user_id = request.user_id
        profile = await get_user_profile(user_id)
        created = False
        if not profile:
            await update_user_profile(user_id, {"user_id": user_id})
            created = True
        return AuthResponse(user_id=user_id, created=created)
    except Exception as e:
        print(f"[auth_signup] Error: {e}")
        raise HTTPException(status_code=500, detail=f"Signup error: {str(e)}")

@app.post("/auth/login", response_model=AuthResponse)
async def auth_login(request: LoginRequest):
    try:
        user_id = request.user_id
        profile = await get_user_profile(user_id)
        created = False
        if not profile:
            await update_user_profile(user_id, {"user_id": user_id})
            created = True
        return AuthResponse(user_id=user_id, created=created)
    except Exception as e:
        print(f"[auth_login] Error: {e}")
        raise HTTPException(status_code=500, detail=f"Login error: {str(e)}")

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Conversational chat endpoint that gathers user requirements"""
    try:
        user_id = request.user_id
        message = request.message
        print(f"[chat] User {user_id}: {message}")
        
        # Get or create user profile
        profile = await get_user_profile(user_id)
        if not profile:
            profile = {"user_id": user_id}
        
        # Save user message to chat history
        await chat_history_collection.insert_one({
            "user_id": user_id,
            "chat_id": request.chat_id,
            "role": "user",
            "message": message,
            "timestamp": request.timestamp or None
        })
        
        # Generate conversational response and check if requirements are complete
        # Note: generate_conversational_response now saves profile updates internally
        response_text, requirements_complete = await generate_conversational_response(message, profile, user_id)
        
        jobs = []
        try:
            asyncio.create_task(_scrape_and_save_jobs(user_id, profile, message))
            if requirements_complete:
                response_text = "Perfect! I have your details. Searching for jobs now… you'll see results shortly."
        except Exception as scrape_error:
            print(f"[chat] Scheduling scrape error: {scrape_error}")
        
        # Save assistant response
        await chat_history_collection.insert_one({
            "user_id": user_id,
            "chat_id": request.chat_id,
            "role": "assistant",
            "message": response_text,
            "jobs": jobs,
            "timestamp": None
        })
        
        return ChatResponse(message=response_text, jobs=jobs, requirements_complete=requirements_complete)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"[chat] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/chat/history")
async def get_chat_history(user_id: str = None, limit: int = 50):
    """Get chat history for a specific user or all users"""
    query = {"user_id": user_id} if user_id else {}
    history = await chat_history_collection.find(query).sort("_id", -1).limit(limit).to_list(length=limit)
    # Reverse to get chronological order
    history.reverse()
    return {"history": history}

@app.get("/jobs/user/{user_id}")
async def get_user_jobs(user_id: str, limit: int = 50):
    """Get all jobs scraped for a specific user"""
    try:
        jobs = await jobs_collection.find({"from_user": user_id}).sort("_id", -1).limit(limit).to_list(length=limit)
        return {
            "user_id": user_id,
            "total_jobs": len(jobs),
            "jobs": jobs
        }
    except Exception as e:
        print(f"[get_user_jobs] Error: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching jobs: {str(e)}")

@app.get("/profile/{user_id}")
async def get_profile(user_id: str):
    """Get user profile"""
    try:
        from app.database import user_profiles_collection
        profile = await user_profiles_collection.find_one({"user_id": user_id})
        if not profile:
            raise HTTPException(status_code=404, detail="User profile not found")
        return profile
    except HTTPException:
        raise
    except Exception as e:
        print(f"[get_profile] Error: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching profile: {str(e)}")
 Simplified