import base64
import asyncio
from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from playwright.async_api import async_playwright

# For OpenAI GPT-4.1
import os
import requests as sync_requests


# from openai import OpenAI

# if OpenAI:
#     openai_client = OpenAI(api_key=OPENAI_API_KEY)
# else:
#     openai_client = None


# print("openai_client\n\n\n",openai_client)
app = FastAPI()

class ScrapeAction(BaseModel):
    # Placeholder for future action support
    pass

class ScrapeRequest(BaseModel):
    url: str
    actions: Optional[List[ScrapeAction]] = []
    snapshot: Optional[bool] = False
    screenshot: Optional[bool] = False
    wait: Optional[int] = 3000  # milliseconds


@app.post("/tools/playwright/scrape")
async def scrape_endpoint(req: ScrapeRequest):
    print(f"[playwright_mcp_server] Received scrape request: {req}")
    result: Dict[str, Any] = {"url": req.url}
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            print(f"[playwright_mcp_server] Navigating to URL: {req.url}")
            await page.goto(req.url)
            if req.wait:
                print(f"[playwright_mcp_server] Waiting for {req.wait} ms")
                await asyncio.sleep(req.wait / 1000.0)
            # Actions could be implemented here if needed

            if req.snapshot:
                content = await page.content()
                print(f"[playwright_mcp_server] Collected HTML snapshot, length: {len(content)}")
                result["content"] = content
            if req.screenshot:
                screenshot_bytes = await page.screenshot(full_page=True)
                print(f"[playwright_mcp_server] Collected screenshot, bytes: {len(screenshot_bytes)}")
                result["screenshot"] = base64.b64encode(screenshot_bytes).decode("utf-8")
            # Optionally, add meta info
            result["meta"] = {
                "title": await page.title(),
                "url": page.url,
            }
            await browser.close()
        print(f"[playwright_mcp_server] Returning result with keys: {list(result.keys())}")
        return result
    except Exception as e:
        print(f"[playwright_mcp_server] Exception: {e}")
        return {"error": str(e), "url": req.url}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("playwright_mcp_server:app", host="0.0.0.0", port=8932, reload=False)



