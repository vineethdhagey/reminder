# App.py Summary Report

## What It Does
`app.py` is an AI-powered event schedule fetcher that:
- Searches Google for event information using SerpAPI
- Scrapes webpage content and cleans it
- Uses DeepSeek AI to extract structured event data
- Saves results to JSON and sends to a webhook

## Key Components

### EventScheduleFetcher Class
- **search_events()**: Searches Google and returns relevant URLs
- **fetch_webpage_content()**: Downloads and cleans webpage text
- **extract_event_info_with_ai()**: Uses AI to parse events from content
- **fetch_event_schedules()**: Main orchestrator that runs the full pipeline

### Main Function
- Sets up API keys from environment variables
- Defines search queries (currently NBA-focused)
- Runs the fetcher and handles webhook delivery

## Workflow

```
1. Search → 2. Scrape → 3. AI Extract → 4. Save JSON → 5. Send Webhook
```

## Pseudocode

```
CLASS EventScheduleFetcher:
    search_events(query):
        CALL SerpAPI with query
        RETURN list of URLs and titles

    fetch_webpage_content(url):
        GET webpage, clean HTML
        RETURN readable text

    extract_event_info_with_ai(content, query):
        SEND to DeepSeek AI with prompt
        PARSE JSON response
        RETURN structured events

    fetch_event_schedules(queries):
        FOR EACH query:
            GET search results
            FOR EACH URL:
                GET content
                EXTRACT events with AI
                ADD metadata
        SAVE all events to JSON
        RETURN results

MAIN:
    LOAD API keys
    CREATE fetcher
    RUN fetch_event_schedules
    SEND results to webhook
```

## Key Features
- **AI-Powered**: Uses DeepSeek for intelligent content parsing
- **Multi-Source**: Combines data from multiple search results
- **Structured Output**: Consistent JSON format for all events
- **Automated Delivery**: Sends results to webhook automatically
- **Error Handling**: Graceful failure management
- **Rate Limited**: Respects API limits with delays

## Dependencies
- requests (HTTP client)
- BeautifulSoup (HTML parsing)
- serpapi (Google search)
- JsonSender (webhook delivery)

## Usage
```bash
python app.py
```
Requires API keys for DeepSeek and SerpAPI set as environment variables.

---

*Concise analysis of the event fetching system*
