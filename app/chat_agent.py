"""
Conversational AI agent for gathering user requirements
"""
import os
import json
import re
from openai import OpenAI
from typing import Dict, Optional, Tuple
from app.database import user_profiles_collection

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Required fields we need to gather from user
REQUIRED_FIELDS = {
    "location": "Where are you located or where do you want to work?",
    "skills": "What are your key skills?",
    "job_preferences": "What type of job are you looking for?",
    "experience_level": "What is your experience level?",
    "career_goals": "What are your career goals?"
}

async def get_user_profile(user_id: str) -> Optional[Dict]:
    """Get user profile from database"""
    profile = await user_profiles_collection.find_one({"user_id": user_id})
    return profile

async def update_user_profile(user_id: str, updates: Dict):
    """Update user profile in database"""
    await user_profiles_collection.update_one(
        {"user_id": user_id},
        {"$set": updates},
        upsert=True
    )

def check_requirements_complete(profile: Dict) -> bool:
    """Check if all required fields are filled"""
    if not profile:
        return False
    return all(profile.get(field) for field in REQUIRED_FIELDS.keys())

async def extract_user_info(user_message: str, current_profile: Dict) -> Dict:
    """Use OpenAI to extract user information from their message"""
    
    # Simple keyword-based extraction as fallback
    extracted = {}
    message_lower = user_message.lower()
    message_stripped = user_message.strip()
    
    # Location extraction
    location_keywords = ["in ", "from ", "located in", "based in", "live in", "work in"]
    for keyword in location_keywords:
        if keyword in message_lower:
            # Extract text after the keyword
            parts = message_lower.split(keyword)
            if len(parts) > 1:
                location_part = parts[1].split()[0:3]  # Take up to 3 words
                location = " ".join(location_part).strip(".,!?")
                if location and len(location) > 1:
                    extracted["location"] = location.title()
                    break
    if "remote" in message_lower and "location" not in extracted:
        extracted["location"] = "Remote"
    if "location" not in extracted:
        tokens = [t for t in re.split(r"\s+", message_stripped) if t]
        only_letters = all(re.fullmatch(r"[A-Za-z\-\.]+", t or "") for t in tokens)
        stop = {"hi","hello","hey","yo","sup","thanks","thank you"}
        job_guard = ["developer","engineer","manager","analyst","designer","full-stack","backend","frontend","devops","qa","job","jobs","work","role","looking"]
        has_job_kw = any(kw in message_lower for kw in job_guard)
        if not has_job_kw and 1 <= len(tokens) <= 4 and only_letters:
            candidate = re.sub(r"[^A-Za-z\s\-]", "", message_stripped).strip()
            if candidate and len(candidate) >= 3 and candidate.lower() not in stop:
                extracted["location"] = candidate.title()
    
    # Skills extraction
    common_skills = ["python", "javascript", "java", "react", "node", "sql", "aws", "docker", "kubernetes", "fastapi", "django", "flask"]
    found_skills = []
    for skill in common_skills:
        if skill in message_lower:
            found_skills.append(skill.title())
    if found_skills:
        extracted["skills"] = found_skills
    
    # Job preferences
    job_keywords = ["developer", "engineer", "manager", "analyst", "designer", "remote", "full-stack", "backend", "frontend"]
    for keyword in job_keywords:
        if keyword in message_lower:
            extracted["job_preferences"] = keyword
            break
    
    # Experience level
    exp_keywords = {"junior": "junior", "senior": "senior", "mid": "mid-level", "entry": "entry-level", "lead": "lead", "principal": "principal"}
    for keyword, level in exp_keywords.items():
        if keyword in message_lower:
            extracted["experience_level"] = level
            break
    if "experience_level" not in extracted:
        if "no experience" in message_lower or "no exp" in message_lower:
            extracted["experience_level"] = "entry-level"
        elif "fresh graduate" in message_lower or "recent graduate" in message_lower or "university graduate" in message_lower or "graduate" in message_lower:
            extracted["experience_level"] = "entry-level"
        else:
            years_match = re.search(r"(\d+)\s*(?:years|year)\s*(?:of)?\s*experience", message_lower)
            if years_match:
                years = int(years_match.group(1))
                if years == 0:
                    extracted["experience_level"] = "entry-level"
                elif years <= 2:
                    extracted["experience_level"] = "junior"
                elif years <= 4:
                    extracted["experience_level"] = "mid-level"
                else:
                    extracted["experience_level"] = "senior"

    # Career goals
    if "career_goals" not in extracted:
        patterns = [
            r"i\s+want\s+to\s+(?:be|become|work\s+as)\s+(.+)",
            r"i\s+want\s+to\s+(.+)",
            r"i\s+aim\s+to\s+(.+)",
            r"i\s+aspire\s+to\s+(.+)",
            r"my\s+goal\s+is\s+to\s+(.+)",
            r"my\s+goals\s+are\s+to\s+(.+)",
            r"my\s+career\s+goal(?:s)?\s+(?:is|are)\s+(.+)",
            r"i\s+would\s+like\s+to\s+(.+)"
        ]
        goal = None
        for pat in patterns:
            m = re.search(pat, message_lower)
            if m:
                goal = m.group(1)
                break
        if goal:
            goal_clean = re.sub(r"[\r\n]", " ", goal)
            goal_clean = re.sub(r"\s{2,}", " ", goal_clean).strip(" .!?,")
            if goal_clean:
                extracted["career_goals"] = goal_clean
    
    print(f"[chat_agent] Simple extraction found: {extracted}")
    
    # Try OpenAI extraction as enhancement
    try:
        prompt = f"""
        Extract user information from their message and return as JSON.
        Current profile: {current_profile}
        
        User message: "{user_message}"
        
        Extract any of these fields if mentioned:
        - location: city/country where they want to work (e.g., "New York", "London", "Remote")
        - skills: list of technical skills (return as array)
        - job_preferences: type of job they want (e.g., "software engineer", "data analyst")
        - experience_level: their experience level (junior/mid-level/senior/entry-level)
        - career_goals: what they want to achieve in their career
        
        Return ONLY a valid JSON object. If nothing is found, return {{}}.
        Examples:
        {{"location": "New York"}}
        {{"skills": ["Python", "React"]}}
        {{"job_preferences": "software engineer"}}
        """
        
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": prompt}],
            temperature=0.1
        )
        content = response.choices[0].message.content.strip()
        
        # Clean up the response
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join([line for line in lines if not line.startswith("```")])
        if content.startswith("json"):
            content = content[4:].strip()
        
        ai_extracted = json.loads(content)
        print(f"[chat_agent] AI extraction found: {ai_extracted}")
        
        # Merge AI results with simple extraction (AI takes priority)
        for key, value in ai_extracted.items():
            if value:
                extracted[key] = value
                
    except Exception as e:
        print(f"[chat_agent] AI extraction failed: {e}")
        # Continue with simple extraction results
    
    print(f"[chat_agent] Final extracted info: {extracted}")
    return extracted

async def generate_conversational_response(user_message: str, profile: Dict, user_id: str) -> Tuple[str, bool]:
    """
    Generate a conversational response that asks for missing information
    Returns: (response_message, requirements_complete)
    """
    print(f"[chat_agent] Starting with profile: {profile}")
    print(f"[chat_agent] User message: {user_message}")
    
    # Extract info from current message
    extracted = await extract_user_info(user_message, profile)
    
    # Update profile with extracted info
    profile_updated = False
    if extracted:
        for key, value in extracted.items():
            if value and value != profile.get(key):  # Only update if different
                profile[key] = value
                profile_updated = True
                print(f"[chat_agent] Updated profile field '{key}': {value}")
        
        # Save updates to database immediately if anything changed
        if profile_updated:
            await update_user_profile(user_id, profile)
            print(f"[chat_agent] Profile saved to database for user {user_id}")
    
    print(f"[chat_agent] Current profile after extraction: {profile}")
    
    # Check what's still missing
    missing_fields = []
    for field in REQUIRED_FIELDS.keys():
        value = profile.get(field)
        if not value or (isinstance(value, list) and len(value) == 0):
            missing_fields.append(field)
    
    print(f"[chat_agent] Missing fields: {missing_fields}")
    
    if not missing_fields:
        return "Great! I have all the information I need. Let me search for jobs that match your profile...", True
    
    # If this is the first interaction, start with location
    if len(profile.keys()) <= 1:  # Only has user_id
        return "Hi! I'd love to help you find the perfect job. " + REQUIRED_FIELDS["location"], False
    
    # Generate conversational response asking for next missing field
    next_field = missing_fields[0]
    
    # Create acknowledgment for what they just shared
    acknowledgment = ""
    if profile_updated:
        if "location" in extracted:
            acknowledgment = f"Great! I see you're looking in {extracted['location']}. "
        elif "skills" in extracted:
            skills_str = ", ".join(extracted["skills"]) if isinstance(extracted["skills"], list) else extracted["skills"]
            acknowledgment = f"Excellent! I noted your skills: {skills_str}. "
        elif "job_preferences" in extracted:
            acknowledgment = f"Perfect! Looking for {extracted['job_preferences']} roles. "
        elif "experience_level" in extracted:
            acknowledgment = f"Got it! {extracted['experience_level']} level experience. "
        elif "career_goals" in extracted:
            acknowledgment = f"Thanks for sharing your career goals. "
    
    # Ask for the next missing field
    question = REQUIRED_FIELDS[next_field]
    
    return acknowledgment + question, False
