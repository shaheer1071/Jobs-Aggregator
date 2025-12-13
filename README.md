# Jobs-Aggregator

## Model Context Protocol Server

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Set your OpenAI API key:
   ```
   export OPENAI_API_KEY=your-key-here
   ```

3. Run the server:
   ```
   uvicorn app.main:app --reload
   ```

## Usage

### 1. Start the Playwright MCP Server

```bash
python playwright_mcp_server.py
```

### 2. Start the FastAPI App

```bash
uvicorn app.main:app --reload
```

### 3. Query the FastAPI App

#### Using Postman

1. **Start both servers** as described above.
2. **Open Postman** and create a new request:
   - **Method:** POST
   - **URL:** `http://localhost:8000/query`
   - **Headers:**  
     - `Content-Type: application/json`
   - **Body:**  
     - Select "raw"
     - Choose "JSON"
     - Paste this:
```json
{
  "query": "Find me a LinkedIn job for Data Scientist in Berlin"
}
```
3. **Send the request** and you will receive a JSON response with job details.

POST to `/query` with JSON:
```json
{"query": "Find me a LinkedIn job for Data Scientist in Berlin"}
```

### 4. (Optional) Test Playwright MCP Server Directly in Postman

- **Method:** POST  
- **URL:** `http://localhost:8932/tools/playwright/scrape`
- **Headers:**  
  - `Content-Type: application/json`
- **Body (raw, JSON):**
```json
{
  "url": "https://www.linkedin.com/jobs/search/?keywords=Data%20Scientist%20Berlin",
  "actions": [],
  "snapshot": true,
  "screenshot": true,
  "wait": 3000
}
```

The response will include the HTML content and a base64-encoded screenshot of the LinkedIn job search page.
