#!/usr/bin/env python3
"""
Event Schedule Fetcher using DeepSeek AI API and SerpAPI
Fetches sports events and other event schedules from Google search results
Outputs structured JSON data with event information
"""

import json
import requests
from datetime import datetime, timezone, timedelta
import re
from typing import List, Dict, Any
import os
from bs4 import BeautifulSoup
import time
from dotenv import load_dotenv
from serpapi import search
from JsonSender import send_event_schedules_to_webhook

class EventScheduleFetcher:
    def __init__(self, deepseek_api_key: str, serpapi_key: str):
        """
        Initialize the Event Schedule Fetcher
        
        Args:
            deepseek_api_key: Your DeepSeek AI API key
            serpapi_key: Your SerpAPI key
        """
        self.deepseek_api_key = deepseek_api_key
        self.serpapi_key = serpapi_key
        self.deepseek_base_url = "https://api.deepseek.com/v1/chat/completions"
        self.serpapi_base_url = "https://serpapi.com/search.json"

        # Timezone mapping for common locations
        self.timezone_map = {
            'london': 'Europe/London',
            'paris': 'Europe/Paris',
            'berlin': 'Europe/Berlin',
            'madrid': 'Europe/Madrid',
            'rome': 'Europe/Rome',
            'new york': 'America/New_York',
            'los angeles': 'America/Los_Angeles',
            'chicago': 'America/Chicago',
            'miami': 'America/New_York',
            'tokyo': 'Asia/Tokyo',
            'beijing': 'Asia/Shanghai',
            'shanghai': 'Asia/Shanghai',
            'hong kong': 'Asia/Hong_Kong',
            'singapore': 'Asia/Singapore',
            'sydney': 'Australia/Sydney',
            'melbourne': 'Australia/Melbourne',
            'dubai': 'Asia/Dubai',
            'moscow': 'Europe/Moscow',
            'istanbul': 'Europe/Istanbul'
        }

    def analyze_query_intent(self, query: str) -> Dict[str, Any]:
        """
        Analyze if the user query is asking for event information or requesting to add/manage events.

        Args:
            query: User query string

        Returns:
            Dictionary with intent analysis results
        """
        # First check for action keywords that indicate adding/reminding
        action_keywords = ["add", "remind", "schedule", "book", "register", "save", "set reminder", "put in calendar"]
        query_lower = query.lower()

        is_action = any(keyword in query_lower for keyword in action_keywords)

        if is_action:
            # It's an action request (add/remind)
            return {
                "is_event_query": True,  # Still event-related
                "intent_type": "add",
                "confidence": 0.9,
                "reason": "Query contains action keywords like 'add', 'remind', etc."
            }

        prompt = f"""
        Analyze the following user query and determine if they are asking for information about events such as sports games, concerts, conferences, festivals, or similar scheduled events.

        Query: "{query}"

        Respond with valid JSON in this exact format:
        {{
            "is_event_query": true/false,
            "confidence": 0.0-1.0,
            "reason": "brief explanation of your decision"
        }}

        Examples of event queries:
        - "When is the next football match?"
        - "Find concerts in New York"
        - "What are the upcoming F1 races?"
        - "Schedule for tennis tournaments"

        Examples of non-event queries:
        - "Hello"
        - "How are you?"
        - "What's the weather like?"
        - "Tell me a joke"
        - "Add this event to my calendar" (handled separately as action)
        - "Remind me about the concert" (handled separately as action)
        """

        try:
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an expert at analyzing user intent for event-related queries. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 200
            }

            headers = {
                "Authorization": f"Bearer {self.deepseek_api_key}",
                "Content-Type": "application/json"
            }

            response = requests.post(self.deepseek_base_url,
                                   json=payload,
                                   headers=headers,
                                   timeout=30)
            response.raise_for_status()

            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]

            # Parse JSON response
            try:
                parsed = json.loads(ai_response)
                return {
                    "is_event_query": parsed.get("is_event_query", False),
                    "intent_type": "search" if parsed.get("is_event_query", False) else "other",
                    "confidence": parsed.get("confidence", 0.0),
                    "reason": parsed.get("reason", "Unable to determine")
                }
            except json.JSONDecodeError:
                print(f"Error parsing intent analysis JSON: {ai_response}")
                return {
                    "is_event_query": False,
                    "intent_type": "other",
                    "confidence": 0.0,
                    "reason": "Failed to parse AI response"
                }

        except Exception as e:
            print(f"Error analyzing query intent: {e}")
            return {
                "is_event_query": False,
                "intent_type": "other",
                "confidence": 0.0,
                "reason": f"Analysis failed: {str(e)}"
            }

    def extract_event_from_query(self, query: str) -> Dict[str, Any]:
        """
        Extract event details directly from user query using AI, without web search.
        
        Args:
            query: User query string like "add stockholm jazz festival on October 15"
            
        Returns:
            Dictionary with extracted event information or empty dict if extraction fails
        """
        prompt = f"""
        Extract event details from the following user query. The user wants to add this event to their calendar.
        
        Query: "{query}"
        
        Try to extract as much information as possible. If information is missing, use reasonable defaults or leave as "TBD".
        - Event name: Main name of the event
        - Date: In YYYY-MM-DD format if possible, otherwise "TBD"
        - Time: In HH:MM format if possible, otherwise "TBD"
        - Location: Venue or city if mentioned
        - Event type: concert, sports, festival, etc.
        
        Respond with valid JSON in this exact format:
        {{
            "event_name": "Extracted event name",
            "date": "YYYY-MM-DD or TBD",
            "time": "HH:MM or TBD",
            "location": "Location or TBD",
            "event_type": "type or TBD",
            "additional_info": "Any other details"
        }}
        
        Examples:
        - "Add Stockholm Jazz Festival" -> {{"event_name": "Stockholm Jazz Festival", "date": "TBD", "time": "TBD", "location": "Stockholm", "event_type": "festival", "additional_info": ""}}
        - "Remind me about the F1 race in Monza on September 1 at 3 PM" -> {{"event_name": "F1 Monza Grand Prix", "date": "2025-09-01", "time": "15:00", "location": "Monza", "event_type": "sports", "additional_info": "Formula 1 race"}}
        """

        try:
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an expert at extracting event details from natural language queries. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 300
            }

            headers = {
                "Authorization": f"Bearer {self.deepseek_api_key}",
                "Content-Type": "application/json"
            }

            response = requests.post(self.deepseek_base_url,
                                   json=payload,
                                   headers=headers,
                                   timeout=30)
            response.raise_for_status()

            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]

            # Parse JSON response
            try:
                parsed = json.loads(ai_response)
                # Ensure all fields have proper defaults and are never None
                return {
                    "id": 1,
                    "event_name": str(parsed.get("event_name", "Unknown Event") or "Unknown Event"),
                    "date": str(parsed.get("date", "TBD") or "TBD"),
                    "time": str(parsed.get("time", "TBD") or "TBD"),
                    "location": str(parsed.get("location", "TBD") or "TBD"),
                    "event_type": str(parsed.get("event_type", "event") or "event"),
                    "additional_info": str(parsed.get("additional_info", "") or ""),
                    "source_url": "",
                    "source_title": "Extracted from query"
                }
            except json.JSONDecodeError:
                print(f"Error parsing event extraction JSON: {ai_response}")
                return {}
            except Exception as e:
                print(f"Unexpected error in event extraction: {e}")
                return {}

        except Exception as e:
            print(f"Error extracting event from query: {e}")
            return {}

    def adjust_time_for_location(self, event_time: str, location: str) -> str:
        """
        Adjust event time based on location/venue timezone

        Args:
            event_time: Original time string (e.g., "15:00", "3:00 PM")
            location: Location/venue string

        Returns:
            Adjusted time string with timezone info
        """
        try:
            # Extract timezone from location
            location_lower = location.lower()
            detected_timezone = None

            for city, tz in self.timezone_map.items():
                if city in location_lower:
                    detected_timezone = tz
                    break

            if not detected_timezone:
                # Default to UTC if no timezone detected
                return f"{event_time} UTC"

            # For simplicity, just append the timezone info
            # In a real implementation, you'd use pytz for proper conversion
            return f"{event_time} ({detected_timezone})"

        except Exception as e:
            print(f"Error adjusting time: {e}")
            return f"{event_time} (Timezone unknown)"
        
    def search_events(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """
        Search for events using SerpAPI
        
        Args:
            query: Search query for events
            num_results: Number of results to return
            
        Returns:
            List of search results with URLs and snippets
        """
        params = {
            "engine": "google",
            "q": query,
            "api_key": self.serpapi_key,
            "num": num_results,
            "gl": "us",
            "hl": "en"
        }
        
        try:
            data = search(params)
            
            results = []
            if "organic_results" in data:
                for result in data["organic_results"]:
                    results.append({
                        "title": result.get("title", ""),
                        "link": result.get("link", ""),
                        "snippet": result.get("snippet", ""),
                        "source": result.get("source", "")
                    })
            
            return results
            
        except Exception as e:
            print(f"Error searching events: {e}")
            return []
    
    def fetch_webpage_content(self, url: str) -> str:
        """
        Fetch and clean webpage content
        
        Args:
            url: URL to fetch content from
            
        Returns:
            Cleaned text content from the webpage
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Extract text content
            text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Limit text length to avoid API limits
            return text[:8000]
            
        except Exception as e:
            print(f"Error fetching webpage {url}: {e}")
            return ""
    
    def extract_event_info_with_ai(self, content: str, search_query: str) -> List[Dict[str, Any]]:
        """
        Use DeepSeek AI with MCP tool calling to extract structured event information from content

        Args:
            content: Raw text content from webpage
            search_query: Original search query for context

        Returns:
            List of extracted event information
        """
        # MCP Tool definitions
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "adjust_event_time",
                    "description": "Adjust event time based on location timezone",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "event_time": {
                                "type": "string",
                                "description": "Original time string (e.g., '15:00', '3:00 PM')"
                            },
                            "location": {
                                "type": "string",
                                "description": "Location/venue string"
                            }
                        },
                        "required": ["event_time", "location"]
                    }
                }
            }
        ]

        prompt = f"""
        Extract event schedule information from the following content. The original search query was: "{search_query}"

        IMPORTANT: Extract the MAIN EVENT information, not practice sessions or qualifying.
        - For sports/racing: Use the single main event date and start time
        - For concerts/conferences: Use the main performance/presentation date and time
        - Keep event names concise but descriptive
        - Use proper date format YYYY-MM-DD and time format HH:MM

        Please extract events and return them in this exact JSON format:
        {{
            "events": [
                {{
                    "event_name": "Event Name (keep concise)",
                    "date": "YYYY-MM-DD (single date only)",
                    "time": "HH:MM (event start time only)",
                    "location": "Location/Venue",
                    "teams_or_participants": ["Team1", "Team2"] or leave empty [],
                    "event_type": "sports/concert/conference/etc",
                    "status": "scheduled/live/completed/cancelled",
                    "additional_info": "Any other relevant information"
                }}
            ]
        }}

        If you need to adjust times for locations, use the adjust_event_time tool.

        Content to analyze:
        {content[:6000]}

        Only return valid JSON. If no events are found, return {{"events": []}}.
        """

        # MCP Context: Maintain conversation state for tool chaining
        messages = [
            {
                "role": "system",
                "content": "You are an expert at extracting structured event information from text. You have access to tools for additional processing. Always return valid JSON format for event extraction."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        max_iterations = 3  # Allow up to 3 tool call iterations
        for iteration in range(max_iterations):
            try:
                payload = {
                    "model": "deepseek-chat",
                    "messages": messages,
                    "tools": tools,
                    "temperature": 0.1,
                    "max_tokens": 2000
                }

                headers = {
                    "Authorization": f"Bearer {self.deepseek_api_key}",
                    "Content-Type": "application/json"
                }

                response = requests.post(self.deepseek_base_url,
                                       json=payload,
                                       headers=headers,
                                       timeout=60)
                response.raise_for_status()

                result = response.json()
                ai_message = result["choices"][0]["message"]

                # Add AI response to conversation
                messages.append(ai_message)

                # Check for tool calls
                if "tool_calls" in ai_message and ai_message["tool_calls"]:
                    # Execute tool calls
                    for tool_call in ai_message["tool_calls"]:
                        if tool_call["function"]["name"] == "adjust_event_time":
                            args = json.loads(tool_call["function"]["arguments"])
                            adjusted_time = self.adjust_time_for_location(
                                args["event_time"],
                                args["location"]
                            )
                            # Add tool result to conversation
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call["id"],
                                "content": adjusted_time
                            })
                    # Continue conversation with tool results
                    continue
                else:
                    # No more tool calls, parse final response
                    ai_response = ai_message["content"]

                    # Try to parse JSON response
                    try:
                        # Clean the response to extract JSON
                        json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
                        if json_match:
                            json_str = json_match.group(0)
                            parsed_data = json.loads(json_str)
                            return parsed_data.get("events", [])
                        else:
                            print("No JSON found in AI response")
                            return []

                    except json.JSONDecodeError as e:
                        print(f"Error parsing AI JSON response: {e}")
                        print(f"AI Response: {ai_response}")
                        return []

            except requests.exceptions.RequestException as e:
                print(f"Error calling DeepSeek API: {e}")
                return []

        # If max iterations reached without final response
        print("Max tool call iterations reached")
        return []
    
    def fetch_event_schedules(self, queries: List[str], output_file: str = "event_schedules.json") -> Dict[str, Any]:
        """
        Main function to fetch event schedules for multiple queries
        
        Args:
            queries: List of search queries for different types of events
            output_file: Name of output JSON file
            
        Returns:
            Dictionary containing all extracted events
        """
        all_events = []
        query_results = {}
        
        print(f"Starting event schedule fetch for {len(queries)} queries...")
        
        for query in queries:
            print(f"\nProcessing query: '{query}'")
            query_events = []
            
            # Search for events
            search_results = self.search_events(query, num_results=5)
            
            if not search_results:
                print(f"No search results found for: {query}")
                continue
            
            # Process each search result
            for i, result in enumerate(search_results[:3]):  # Limit to top 3 results
                print(f"  Processing result {i+1}: {result['title'][:50]}...")
                
                # Fetch webpage content
                content = self.fetch_webpage_content(result['link'])
                
                if not content:
                    continue
                
                # Extract events using AI
                events = self.extract_event_info_with_ai(content, query)

                # Add source information to each event and ensure all fields are properly defined
                for event in events:
                    # Ensure all required fields are present and properly typed for Pipedream compatibility
                    event['event_name'] = str(event.get('event_name', 'Unknown Event') or 'Unknown Event')
                    event['date'] = str(event.get('date', 'TBD') or 'TBD')
                    event['time'] = str(event.get('time', 'TBD') or 'TBD')
                    event['location'] = str(event.get('location', 'TBD') or 'TBD')
                    event['event_type'] = str(event.get('event_type', 'event') or 'event')
                    event['additional_info'] = str(event.get('additional_info', '') or '')
                    # Ensure teams_or_participants is always an array
                    teams_participants = event.get('teams_or_participants', [])
                    if not isinstance(teams_participants, list):
                        teams_participants = []
                    event['teams_or_participants'] = teams_participants
                    event['status'] = str(event.get('status', 'scheduled') or 'scheduled')

                    # Add source information
                    event['source_url'] = result['link']
                    event['source_title'] = result['title']
                    event['extracted_at'] = datetime.now().isoformat()
                
                query_events.extend(events)
                
                # Rate limiting - be nice to APIs
                time.sleep(1)
            
            query_results[query] = query_events
            all_events.extend(query_events)
            
            print(f"  Found {len(query_events)} events for query: {query}")
        
        # Prepare final output
        output_data = {
            "fetch_timestamp": datetime.now().isoformat(),
            "total_events": len(all_events),
            "queries_processed": queries,
            "events_by_query": query_results,
            "all_events": all_events
        }
        
        # Save to JSON file
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            print(f"\nResults saved to {output_file}")
        except Exception as e:
            print(f"Error saving to file: {e}")
        
        return output_data

def main():
    """
    Main function to run the event schedule fetcher
    """
    import sys
    import threading
    from mcp_server import start_mcp_server

    # Load environment variables from .env file
    load_dotenv()

    # API Keys - Replace with your actual keys
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
    SERPAPI_KEY = os.getenv("SERPAPI_KEY")

    # Debug: Print key status (remove after fixing)
    print(f"DEEPSEEK_API_KEY loaded: {'Yes' if DEEPSEEK_API_KEY else 'No'}")
    print(f"SERPAPI_KEY loaded: {'Yes' if SERPAPI_KEY else 'No'}")
    if SERPAPI_KEY:
        print(f"SERPAPI_KEY length: {len(SERPAPI_KEY)}")

    # MCP Configuration
    MCP_ENABLED = os.getenv("MCP_ENABLED", "true").lower() == "true"
    MCP_PORT = int(os.getenv("MCP_PORT", "8000"))

    # Check for environment variables
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", DEEPSEEK_API_KEY)
    SERPAPI_KEY = os.getenv("SERPAPI_KEY", SERPAPI_KEY)

    if DEEPSEEK_API_KEY == "your_deepseek_api_key_here" or SERPAPI_KEY == "your_serpapi_key_here":
        print("Please set your API keys in environment variables or update the script:")
        print("export DEEPSEEK_API_KEY='your_key_here'")
        print("export SERPAPI_KEY='your_key_here'")
        return

    # Initialize fetcher
    fetcher = EventScheduleFetcher(DEEPSEEK_API_KEY, SERPAPI_KEY)

    # Start MCP Server in background thread if enabled
    if MCP_ENABLED:
        def run_mcp_server():
            start_mcp_server()

        mcp_thread = threading.Thread(target=run_mcp_server, daemon=True)
        mcp_thread.start()
        print(f"MCP Server started on port {MCP_PORT}")

    # Check if query is provided as command line argument
    if len(sys.argv) > 1:
        # Single query mode for API integration
        query = sys.argv[1]
        print(f"🤖 ReminderBot: Let me search for events related to: '{query}'")
        print("⏳ Processing your request...\n")

        results = fetcher.fetch_event_schedules([query], "event_schedules.json")

        events = results.get("all_events", [])
        if not events:
            print("🤖 ReminderBot: Sorry, I couldn't find any events for your query. Try refining your search terms.")
            return

        # Present events to user interactively
        print("🤖 ReminderBot: I found the following events:")
        print("-" * 50)

        for i, event in enumerate(events[:5], 1):  # Show up to 5 events
            event_name = event.get("event_name", "Unknown Event")
            date = event.get("date", "Unknown Date")
            time_str = event.get("time", "Unknown Time")
            location = event.get("location", "Unknown Location")
            event_type = event.get("event_type", "event")

            print(f"{i}. {event_name}")
            print(f"   📅 Date: {date}")
            print(f"   🕐 Time: {time_str}")
            print(f"   📍 Location: {location}")
            print(f"   🎯 Type: {event_type}")
            print()

        # Interactive decision
        while True:
            print("🤖 ReminderBot: Would you like me to add these events to your calendar?")
            print("Options:")
            print("1. Yes, add all events to calendar")
            print("2. No, don't add any events")
            print("3. Let me choose which events to add")
            print("4. Search for something else")

            try:
                choice = input("Enter your choice (1-4): ").strip()

                if choice == "1":
                    print("\n⏳ Sending events to calendar...")
                    webhook_success = send_event_schedules_to_webhook("event_schedules.json")
                    if webhook_success:
                        print("✅ Successfully added events to your calendar!")
                    else:
                        print("❌ Failed to add events to calendar. Please check your webhook configuration.")
                    break

                elif choice == "2":
                    print("\n🤖 ReminderBot: No problem! Events not added to calendar.")
                    break

                elif choice == "3":
                    # Let user choose specific events
                    selected_indices = []
                    available_events = events[:5]

                    print("\nWhich events would you like to add? (Enter numbers separated by commas, e.g., 1,3,5)")
                    selection = input("Enter event numbers: ").strip()

                    try:
                        indices = [int(x.strip()) - 1 for x in selection.split(',')]
                        valid_indices = [i for i in indices if 0 <= i < len(available_events)]

                        if valid_indices:
                            selected_events = [available_events[i] for i in valid_indices]
                            selected_data = {
                                "fetch_timestamp": datetime.now().isoformat(),
                                "total_events": len(selected_events),
                                "queries_processed": [query],
                                "events_by_query": {query: selected_events},
                                "all_events": selected_events
                            }

                            # Save selected events
                            with open("selected_events.json", 'w', encoding='utf-8') as f:
                                json.dump(selected_data, f, indent=2, ensure_ascii=False)

                            print(f"\n⏳ Sending {len(selected_events)} selected event(s) to calendar...")
                            webhook_success = send_event_schedules_to_webhook("selected_events.json")
                            if webhook_success:
                                print("✅ Successfully added selected events to your calendar!")
                            else:
                                print("❌ Failed to add events to calendar. Please check your webhook configuration.")
                        else:
                            print("❌ No valid events selected.")
                    except ValueError:
                        print("❌ Invalid input. Please enter numbers separated by commas.")
                    break

                elif choice == "4":
                    new_query = input("🤖 ReminderBot: What would you like to search for? ").strip()
                    if new_query:
                        # Recursively call with new query (simplified)
                        print(f"\nSearching for: {new_query}")
                        results = fetcher.fetch_event_schedules([new_query], "event_schedules.json")
                        events = results.get("all_events", [])
                        if events:
                            print(f"Found {len(events)} events. Let's continue with the selection process...")
                            # Continue with the same logic for new events
                        else:
                            print("No events found for the new query.")
                    break

                else:
                    print("❌ Invalid choice. Please enter 1, 2, 3, or 4.")

            except KeyboardInterrupt:
                print("\n\n🤖 ReminderBot: Operation cancelled by user.")
                break
            except Exception as e:
                print(f"❌ An error occurred: {e}")
                break

        return

    # Default batch mode for standalone execution
    event_queries = [
        "what is the next f1 final race in 2025",
        #"Premier League fixtures this week",
        #"UEFA Champions League matches schedule",
        #"NFL games this weekend",
        #"Formula 1 race schedule 2024",
        #"tennis tournaments upcoming ATP",
        #"concerts near me this month",
        #"tech conferences 2024 schedule",
        #"music festivals Europe summer 2024"
    ]

    # Fetch event schedules
    results = fetcher.fetch_event_schedules(event_queries, "event_schedules.json")

    print(f"\n=== SUMMARY ===")
    print(f"Total events found: {results['total_events']}")
    print(f"Queries processed: {len(results['queries_processed'])}")
    print(f"Results saved to: event_schedules.json")

    # Send the generated JSON to webhook
    print(f"\n=== SENDING TO WEBHOOK ===")
    webhook_success = send_event_schedules_to_webhook("event_schedules.json")
    if webhook_success:
        print("Successfully sent event schedules to webhook!")
    else:
        print("Failed to send event schedules to webhook.")

def generate_natural_language_response(results: dict, fetcher: EventScheduleFetcher) -> str:
    """
    Generate a natural language summary of events with options for user actions.

    Args:
        results: The dictionary containing event data.
        fetcher: Instance of EventScheduleFetcher for time adjustment.

    Returns:
        A string containing the natural language response with options.
    """
    events = results.get("all_events", [])
    if not events:
        response = "No events found for your query."
    else:
        response_lines = []
        for event in events[:5]:  # Limit to first 5 events for brevity
            event_name = event.get("event_name", "Unknown Event")
            date = event.get("date", "Unknown Date")
            time_str = event.get("time", "Unknown Time")
            location = event.get("location", "Unknown Location")
            adjusted_time = fetcher.adjust_time_for_location(time_str, location)
            response_lines.append(f"{event_name} on {date} at {adjusted_time} in {location}.")
        response = "\n".join(response_lines)

    options = [
        "1. Send webhook",
        "2. Refine query",
        "3. New query",
        "4. Exit"
    ]

    options_text = "\n".join(options)

    full_response = f"{response}\n\nOptions:\n{options_text}"

    return full_response

if __name__ == "__main__":
    main()
