# TODO: Implement Intent Analysis for Event Queries

## Tasks
- [x] Add `analyze_query_intent` method to `EventScheduleFetcher` class in `app.py`
- [x] Add `extract_event_from_query` method to extract events directly from add requests
- [x] Modify `search_events` endpoint in `api_server.py` to handle add vs search intents differently
- [x] For add intents, extract event from query instead of web search
- [x] For search intents, continue with web search functionality
- [x] Fix frontend addReminder API route to properly handle events array
- [x] Test the changes with event and non-event queries
- [x] Update response handling for different intent types

## Details
- Use DeepSeek AI to determine if user query is asking for event information or requesting to add events
- For add requests (e.g., "add stockholm jazz festival"), extract event details directly from query without web search
- For search requests (e.g., "find concerts in NYC"), use web search to find events
- For non-event queries, return conversational response instead of searching
- Maintain backward compatibility with existing event search functionality
