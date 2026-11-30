# ReminderBot

An AI event assistant. Ask for a schedule in plain language ("Premier League fixtures this week", "F1 calendar"), and ReminderBot finds the events on the web, extracts them into structured JSON with an LLM, and pushes the ones you pick into your calendar through a Pipedream webhook.

## What it does

- Chat interface (Next.js) where you describe the events you care about
- Searches the web with SerpAPI, scrapes the result pages, and extracts events with DeepSeek
- LLM tool-calling loop: the model can call a timezone-adjustment tool while extracting (up to 3 iterations)
- Returns clean JSON (name, date, time, location, participants, type, status, source URL)
- Sends selected events to Pipedream, which creates the calendar entries
- Includes a small tool registry (`mcp_server.py`) that exposes the pipeline steps as callable tools

## Screenshots

![Web interface 1](images/Screenshot%202025-10-11%20164231.png)
![Web interface 2](images/Screenshot%202025-10-11%20164248.png)

## How it works

```
Next.js chat UI  ->  Flask API  ->  EventScheduleFetcher  ->  Pipedream webhook  ->  Calendar
                                     |- SerpAPI search
                                     |- page scraping + cleanup
                                     |- DeepSeek extraction (tool calling)
                                     '- timezone adjustment
```

1. The user sends a message from the chat UI.
2. The backend classifies the intent (event search or general chat).
3. For searches: SerpAPI returns candidate pages, each page is cleaned, and DeepSeek extracts events into a fixed JSON schema.
4. The user selects events, and the backend posts them to the webhook.

## Tech stack

Frontend: Next.js, React, TypeScript, Tailwind
Backend: Python, Flask, Flask-CORS
AI and data: DeepSeek (chat and function calling), SerpAPI, BeautifulSoup
Integration: Pipedream webhooks

## Project structure

```
reminderbot/
  backend/
    app.py            EventScheduleFetcher: search, scrape, extract, timezone
    api_server.py     Flask API used by the frontend
    mcp_server.py     Tool registry wrapping the fetcher's steps
    JsonSender.py     Webhook sender
    test_api.py       API smoke tests
  src/
    app/              Next.js pages and API routes
    components/       Chatbot UI
  screenshots/
```

## Getting started

Requirements: Python 3.8+, Node.js 18+, a DeepSeek API key, a SerpAPI key, a Pipedream account.

Backend:

```bash
cd reminderbot/backend
pip install -r requirements.txt
```

Create `backend/.env`:

```
DEEPSEEK_API_KEY=your_key
SERPAPI_KEY=your_key
```

Set your webhook URL in `JsonSender.py`, then start the API (port 5000):

```bash
python api_server.py
```

Frontend (new terminal):

```bash
cd reminderbot
npm install
npm run dev
```

Open http://localhost:3000.

You can also run the fetcher directly from the command line:

```bash
python app.py "Formula 1 race schedule"
```

## API endpoints (Flask)

| Method | Route | Purpose |
|---|---|---|
| POST | /api/search-events | Chat message in, events or a reply out |
| POST | /api/add-reminders | Send selected events to the webhook |
| GET | /api/health | Health check |

## Webhook payload

```json
{
  "fetch_timestamp": "2026-01-15T10:30:00",
  "total_events": 1,
  "all_events": [
    {
      "event_name": "Arsenal vs Chelsea",
      "date": "2026-01-20",
      "time": "15:00 (Europe/London)",
      "location": "Emirates Stadium, London",
      "teams_or_participants": ["Arsenal", "Chelsea"],
      "event_type": "sports",
      "status": "scheduled",
      "source_url": "https://example.com"
    }
  ]
}
```

## Tool interface

`mcp_server.py` registers four tools in a simple Python registry (`MCPServer.call_tool`). It follows the tool-definition idea behind MCP, but it is a lightweight in-process registry and not a full Model Context Protocol server.

| Tool | Inputs | Output |
|---|---|---|
| search_events | query, num_results | Search results with title, link, snippet |
| fetch_event_details | url, search_query | Extracted events |
| adjust_event_time | event_time, location | Time with timezone |
| send_to_webhook | json_file_path | Success status |

## Known limitations

- Extraction quality depends on the source page; no formal evaluation has been run yet.
- Only the first 6,000 characters of each page are sent to the model.
- Timezone adjustment relies on the model's reading of the venue location.
- `web_scraper.py` is an empty placeholder; scraping currently lives in `app.py`.

## Roadmap

- Build a labeled test set of event queries and measure extraction accuracy
- Move the tool registry to a real MCP server using the `mcp` SDK
- Add retries and caching for search and scraping
- Docker setup for one-command local start

## License

MIT
