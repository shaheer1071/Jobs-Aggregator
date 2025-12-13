import requests
from bs4 import BeautifulSoup
import re
# import time
import os
# import json
# from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()



# Initialize Groq client
# GROQ_API_KEY = os.getenv("GROQ_API_KEY") or "your_groq_api_key_here"
# groq_client = Groq(api_key=GROQ_API_KEY)

# def extract_keywords_with_groq(query: str):
#     """
#     Use Groq to extract job title and location from the query.
#     Functionality is identical to the OpenAI version.
#     """
#     prompt = f"""
#     Check if the given user query is related to job search or job finding.

#     If it is:
#     1. Correct any spelling mistakes in the query based on general English vocabulary.
#     2. Extract the job title and location from the corrected query.
#     3. Return a JSON object with keys 'job_title' and 'location'.
#        - If the location is not mentioned, set its value to null.

#     If the query is not about job searching, return:
#     {{ "job_title": None, "location": None }}

#     Query: {query}

#     JSON:
#     """

#     try:
#         # Call Groq's chat completion endpoint
#         response = groq_client.chat.completions.create(
#             model="mixtral-8x7b-32768",  # Best available text model on Groq
#             messages=[
#                 {"role": "system", "content": prompt}
#             ],
#             temperature=0.2
#         )

#         # Extract the text content
#         content = response.choices[0].message.content.strip()

#         # Try to parse the first JSON object in the response
#         match = re.search(r'\{.*\}', content, re.DOTALL)
#         if match:
#             data = json.loads(match.group(0))
#             return data.get("job_title"), data.get("location")

#         return None, None

#     except Exception as e:
#         print(f"[linkedin_job_search] Groq extraction failed: {e}")
#         return None, None





MCP_SERVER_URL = "http://127.0.0.1:8932/tools/playwright/scrape"

from openai import OpenAI

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai_client = OpenAI(api_key=OPENAI_API_KEY)

def extract_keywords_with_openai(query: str):
    """
    Use OpenAI to extract job title and location from the query.
    """
    # if not openai_client:
    #     # fallback to regex if OpenAI is not available
    #     return extract_job_title_and_location_regex(query)
    prompt = (
        f"""
        Check if the given user query is related to job search or job finding.

        If it is:
        1. Correct any spelling mistakes in the query based on general English vocabulary.
        2. Extract the job title and location from the corrected query.
        3. Return a JSON object with keys 'job_title' and 'location'.
        - If the location is not mentioned, set its value to null.

        If the query is not about job searching, return:
        {{ "job_title": None, "location": None }}

        Query: {query}

        JSON:
        """

    )
    try:
        resp = openai_client.chat.completions.create(
            model="gpt-4.1-2025-04-14",
            messages=[
                {"role": "system", "content": prompt}
            ]
        )
        import json
        content = resp.choices[0].message.content.strip()
        # Try to parse the first JSON object in the response
        m = re.search(r'\{.*\}', content, re.DOTALL)
        print
        if m:
            data = json.loads(m.group(0))
            return data.get("job_title"), data.get("location")
        return None, None
    except Exception as e:
        print(f"[linkedin_job_search] OpenAI extraction failed: {e}")
        return None, None

def extract_job_title_and_location_regex(query: str):
    """
    Extract job title and location (and optionally company) from the query string using regex.
    """
    job_title = None
    location = None
    company = None

    # Try to extract "for <job title> at <company> in <location>"
    m = re.search(r"for (.+?) at ([\w\s,&\-\.]+?)(?: in ([\w\s,]+))?$", query, re.IGNORECASE)
    if m:
        job_title = m.group(1).strip()
        company = m.group(2).strip()
        if m.group(3):
            location = m.group(3).strip()
    else:
        # Try to extract "for <job title> in <location>"
        m = re.search(r"for (.+?) in ([\w\s,]+)", query, re.IGNORECASE)
        if m:
            job_title = m.group(1).strip()
            location = m.group(2).strip()
        else:
            # fallback: just use the whole query as job title
            job_title = query.strip()
    return job_title, location, company

def fetch_job_details_from_url(job_url):
    """
    Use the MCP server to fetch the job details from the job_url.
    This will scroll and click 'see more' if present, and extract title, company, location, posted_date, and description.
    """
    actions = [
        {"type": "scroll", "y": 2000},
        {
            "type": "click_if_exists",
            "selector": "button[aria-label='See more about the job']"
        },
        {
            "type": "click_if_exists",
            "selector": "button[aria-label='Show more']"
        },
        {
            "type": "click_if_exists",
            "selector": "button[aria-label='See more']"
        },
        {
            "type": "click_if_exists",
            "selector": "button[aria-label='Show more details']"
        },
        {"type": "wait", "ms": 2000}
    ]
    payload = {
        "url": job_url,
        "actions": actions,
        "snapshot": True,
        "screenshot": False,
        "wait": 2000
    }
    try:
        resp = requests.post(MCP_SERVER_URL, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        html = data.get("content")
        details = {
            "job_title": None,
            "company": None,
            "location": None,
            "posted_date": None,
            "description": None
        }
        if html:
            soup = BeautifulSoup(html, "html.parser")
            # Try to extract job title, company, location, posted_date, description from the job page
            title = soup.find("h1", class_="top-card-layout__title")
            if not title:
                title = soup.find("h1", class_="topcard__title")
            company = soup.find("a", class_="topcard__org-name-link")
            if not company:
                company = soup.find("span", class_="topcard__flavor")
            location = soup.find("span", class_="topcard__flavor topcard__flavor--bullet")
            if not location:
                location = soup.find("span", class_="topcard__flavor--bullet")
            posted_date = soup.find("span", class_="posted-time-ago__text")
            if not posted_date:
                posted_date = soup.find("span", class_="posted-time-ago__date")
            desc = soup.find("div", class_="show-more-less-html__markup")
            if not desc:
                desc = soup.find("div", class_="description__text")
            if not desc:
                desc = soup.find("section", class_="description")
            details["job_title"] = title.get_text(strip=True) if title else None
            details["company"] = company.get_text(strip=True) if company else None
            details["location"] = location.get_text(strip=True) if location else None
            details["posted_date"] = posted_date.get_text(strip=True) if posted_date else None
            details["description"] = desc.get_text(separator="\n", strip=True) if desc else None
        return details
    except Exception as e:
        print(f"[linkedin_job_search] Exception fetching job details: {e}")
        return {
            "job_title": None,
            "company": None,
            "location": None,
            "posted_date": None,
            "description": None
        }

def get_linkedin_job_details(query: str) -> dict:
    """
    Uses a Playwright MCP server to search LinkedIn Jobs for the query,
    takes a snapshot, and returns the content.
    Also parses the HTML to extract visible job cards' URLs, then fetches full details from each job page.
    """
    # Use OpenAI to extract job title and location
    # job_title, location = extract_keywords_with_openai(query)
    # print(f"[linkedin_job_search] OpenAI extracted job_title: {job_title}, location: {location}")

    # # Fallback to regex/company extraction if OpenAI fails
    # if not job_title and not location:
    #     job_title, location, company = extract_job_title_and_location_regex(query)
    # else:
    #     company = None
    # Use OpenAI to extract job title and location
    job_title, location = extract_keywords_with_openai(query)
    print(f"[linkedin_job_search] OpenAI extracted job_title: {job_title}, location: {location}")
    company = None  # You won't extract company anymore

    print(f"[linkedin_job_search] Final job_title: {job_title}, location: {location}, company: {company}")

    # Build the LinkedIn search URL with job title and location in the right query params
    params = []
    if job_title:
        params.append(f"keywords={requests.utils.quote(job_title)}")
    if location:
        params.append(f"location={requests.utils.quote(location)}")

    # Sort by newest (DD) and filter to last 24h (86400 seconds)
    params.append("sortBy=DD")
    params.append("f_TPR=r604800")

    search_url = f"https://www.linkedin.com/jobs/search/?{'&'.join(params)}"
    

    # params = []
# URL construction:
    params = []
    if job_title:  params.append(f"keywords={requests.utils.quote(job_title)}")
    if location:   params.append(f"location={requests.utils.quote(location)}")
    params.append("sortBy=DD")
    params.append("f_TPR=r604800")
    search_url = "https://www.linkedin.com/jobs/search/?" + "&".join(params)

    # Playwright actions:
    actions = []
    if job_title:
        actions.append({"type":"fill", "selector":"input[aria-label='Search by title, skill, or company']", "value":job_title})
    if location:
        actions.append({"type":"fill", "selector":"input[aria-label='City, state, or zip code']", "value":location})
    actions.append({"type":"click", "selector":"button.jobs-search-box__submit-button"})
    actions.extend([
        {"type":"scroll", "y":1000},
        {"type":"click_if_exists", "selector":"button[aria-label='Date Posted filter']"},
        {"type":"click_if_exists", "selector":"button[aria-label='Past week']"},
        {"type":"click_if_exists", "selector":"button[aria-label='Sort by: Most recent']"},
        {"type":"wait", "ms":2000},
        {"type":"scroll", "y":4000},
        {"type":"wait", "ms":2000},
    ])


    # Always fill job title in the search box if available
    if job_title or location:
        if job_title:
            actions.append({
                "type": "fill",
                "selector": "input[aria-label='Search by title, skill, or company']",
                "value": job_title
            })
        if location:
            actions.append({
                "type": "fill",
                "selector": "input[aria-label='City, state, or zip code']",
                "value": location
            })
        actions.append({
            "type": "click",
            "selector": "button.jobs-search-box__submit-button"
        })
    actions.append({"type": "scroll", "y": 4000})
    actions.append({"type": "wait", "ms": 2000})

    payload = {
        "url": search_url,
        "actions": actions,
        "snapshot": True,
        "screenshot": False,
        "wait": 4000
    }
    print(f"[linkedin_job_search] Sending request to MCP_SERVER_URL: {MCP_SERVER_URL}")
    print(f"[linkedin_job_search] Payload: {payload}")
    try:
        resp = requests.post(MCP_SERVER_URL, json=payload, timeout=60)
        print(f"[linkedin_job_search] MCP server response status: {resp.status_code}")
        resp.raise_for_status()
        data = resp.json()
        print(f"[linkedin_job_search] MCP server response keys: {list(data.keys())}")

        jobs = []
        html = data.get("content")
        job_urls = set()
        if html:
            soup = BeautifulSoup(html, "html.parser")
            # Find job URLs in the new LinkedIn structure
            for div in soup.find_all("div", class_="base-card"):
                job_url = div.find("a", class_="base-card__full-link")
                job_href = job_url["href"] if job_url and job_url.has_attr("href") else None
                if job_href:
                    job_urls.add(job_href)
            # Fallback: try the <li> structure if nothing found
            if not job_urls:
                for li in soup.find_all("li", class_="jobs-search-results__list-item"):
                    job_url = li.find("a", class_="job-card-list__title")
                    job_href = f"https://www.linkedin.com{job_url['href']}" if job_url and job_url.has_attr("href") else None
                    if job_href:
                        job_urls.add(job_href)

        # For each job URL, fetch full details from the job page
        for job_url in list(job_urls):  # Limit to first 10 jobs for performance
            details = fetch_job_details_from_url(job_url)
            details["job_url"] = job_url
            jobs.append(details)

            # job_titles.append(jobs.get("job_title"))

        job_titles = [job.get("job_title") for job in jobs]


        return {
            "job_titles":job_titles,
            "search_url": search_url,
            "jobs": jobs,
            "jobs_urls":list(job_urls)
            # "meta": data.get("meta", {}),
        }
    except Exception as e:
        print(f"[linkedin_job_search] Exception: {e}")
        return {
            "error": str(e),
            "search_url": search_url
        }
