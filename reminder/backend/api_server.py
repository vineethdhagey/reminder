#!/usr/bin/env python3
"""
Flask API Server for ReminderBot Frontend Integration
Provides REST endpoints for event search and reminder management
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from datetime import datetime
from dotenv import load_dotenv
from app import EventScheduleFetcher
from JsonSender import send_event_schedules_to_webhook

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend integration

# Initialize the event fetcher
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")

if not DEEPSEEK_API_KEY or not SERPAPI_KEY:
    print("Error: Missing API keys. Please check your .env file.")
    exit(1)

fetcher = EventScheduleFetcher(DEEPSEEK_API_KEY, SERPAPI_KEY)

@app.route('/api/search-events', methods=['POST'])
def search_events():
    """
    Search for events based on user query
    Expects: {"query": "search term"}
    Returns: {"events": [...], "status": "success"}
    """
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({"error": "Missing 'query' parameter", "status": "error"}), 400

        query = data['query']
        print(f"🔍 Analyzing query: '{query}'")

        # Analyze query intent
        intent_analysis = fetcher.analyze_query_intent(query)
        is_event_query = intent_analysis.get("is_event_query", False)
        intent_type = intent_analysis.get("intent_type", "other")
        confidence = intent_analysis.get("confidence", 0.0)
        reason = intent_analysis.get("reason", "")

        print(f"Intent analysis: is_event_query={is_event_query}, intent_type={intent_type}, confidence={confidence}, reason='{reason}'")

        if not is_event_query:
            # Non-event query - return conversational response
            return jsonify({
                "events": [],
                "total_found": 0,
                "status": "success",
                "reply": "I'm here to help you find and manage event reminders! What events are you interested in? For example, you can ask about sports matches, concerts, or conferences."
            })

        print(f"🔍 Processing query: '{query}'")

        # Handle different intent types
        if intent_type == "add":
            # For add requests, extract event directly from query
            extracted_event = fetcher.extract_event_from_query(query)
            events = [extracted_event] if extracted_event else []
        else:
            # For search requests, fetch events from web
            results = fetcher.fetch_event_schedules([query], "event_schedules.json")
            events = results.get("all_events", [])

        # Format events for frontend
        formatted_events = []
        for event in events[:10]:  # Limit to 10 events
            formatted_events.append({
                "id": len(formatted_events) + 1,
                "event_name": event.get("event_name", "Unknown Event"),
                "date": event.get("date", "Unknown Date"),
                "time": event.get("time", "Unknown Time"),
                "location": event.get("location", "Unknown Location"),
                "event_type": event.get("event_type", "event"),
                "additional_info": event.get("additional_info", ""),
                "source_url": event.get("source_url", ""),
                "source_title": event.get("source_title", "")
            })

        # Generate detailed reply with event information and options
        if events:
            if intent_type == "add":
                # For add requests, focus on adding the event
                reply_parts = [f"I found the event you mentioned:"]
                for i, event in enumerate(events[:1], 1):  # Show only the first event for add requests
                    name = event.get("event_name", "Unknown Event")
                    date = event.get("date", "Unknown Date")
                    time = event.get("time", "Unknown Time")
                    location = event.get("location", "Unknown Location")
                    event_type = event.get("event_type", "event")
                    reply_parts.append(f"{name} - {event_type} on {date} at {time} in {location}")

                reply_parts.append("Would you like to add this to your calendar?")
                reply = " ".join(reply_parts)
                options = [
                    "1. Add to calendar",
                    "2. Search for something else"
                ]
            else:
                # For search requests, show multiple events with options
                reply_parts = [f"I found {len(events)} event(s) for your query:"]
                for i, event in enumerate(events[:3], 1):  # Show details for up to 3 events
                    name = event.get("event_name", "Unknown Event")
                    date = event.get("date", "Unknown Date")
                    time = event.get("time", "Unknown Time")
                    location = event.get("location", "Unknown Location")
                    event_type = event.get("event_type", "event")
                    reply_parts.append(f"{i}. {name} - {event_type} on {date} at {time} in {location}")

                reply = " ".join(reply_parts)
                options = [
                    "1. Add all events to calendar",
                    "2. Choose specific events to add",
                    "3. Search for something else"
                ]
        else:
            reply = f"I couldn't find any events for '{query}'. Try refining your search terms or check for typos."
            options = [
                "1. Try a different search",
                "2. Ask me about event types I can help with"
            ]

        return jsonify({
            "events": formatted_events,
            "total_found": len(events),
            "status": "success",
            "reply": reply,
            "options": options
        })

    except Exception as e:
        print(f"Error in search_events: {e}")
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/add-reminders', methods=['POST'])
def add_reminders():
    """
    Add selected events to calendar via webhook
    Expects: {"events": [...], "query": "original query"}
    Returns: {"status": "success", "message": "..."}
    """
    try:
        data = request.get_json()
        if not data or 'events' not in data:
            return jsonify({"error": "Missing 'events' parameter", "status": "error"}), 400

        selected_events = data['events']
        original_query = data.get('query', 'User selected events')

        if not selected_events:
            return jsonify({"message": "No events selected", "status": "success"})

        print(f"📅 Adding {len(selected_events)} events to calendar")

        # Prepare data for webhook
        webhook_data = {
            "fetch_timestamp": datetime.now().isoformat(),
            "total_events": len(selected_events),
            "queries_processed": [original_query],
            "events_by_query": {original_query: selected_events},
            "all_events": selected_events
        }

        # Save to temporary file
        temp_file = "selected_reminders.json"
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(webhook_data, f, indent=2, ensure_ascii=False)

        # Send to webhook
        webhook_success = send_event_schedules_to_webhook(temp_file)

        if webhook_success:
            return jsonify({
                "message": f"Successfully added {len(selected_events)} events to your calendar!",
                "status": "success"
            })
        else:
            return jsonify({
                "error": "Failed to send to calendar. Please check webhook configuration.",
                "status": "error"
            }), 500

    except Exception as e:
        print(f"Error in add_reminders: {e}")
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "ReminderBot API"
    })

if __name__ == '__main__':
    print("🚀 Starting ReminderBot API Server...")
    print("📡 Server will be available at http://localhost:5000")
    print("🔧 Endpoints:")
    print("   POST /api/search-events - Search for events")
    print("   POST /api/add-reminders - Add events to calendar")
    print("   GET /api/health - Health check")

    app.run(debug=True, host='0.0.0.0', port=5000)
