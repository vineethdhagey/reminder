"""
MCP Server for ReminderBot
Wraps existing EventScheduleFetcher methods as MCP-compliant tools
Enables AI agents to interact with event fetching capabilities via MCP protocol
"""

import os
from typing import Dict, Any, List
from app import EventScheduleFetcher  # Import the existing fetcher class

# Initialize EventScheduleFetcher (requires API keys from env)
fetcher = EventScheduleFetcher(
    deepseek_api_key=os.getenv("DEEPSEEK_API_KEY"),
    serpapi_key=os.getenv("SERPAPI_KEY")
)

class MCPServer:
    """
    Simple MCP Server implementation for ReminderBot
    Provides tool-based interface for event processing
    """

    def __init__(self):
        self.tools = {
            "search_events": self.search_events,
            "fetch_event_details": self.fetch_event_details,
            "adjust_event_time": self.adjust_event_time,
            "send_to_webhook": self.send_to_webhook
        }

    def search_events(self, query: str, num_results: int = 10) -> Dict[str, Any]:
        """
        MCP Tool: Search for events using SerpAPI

        Args:
            query: Search query for events
            num_results: Number of results to return

        Returns:
            List of search results with URLs and snippets
        """
        results = fetcher.search_events(query, num_results)
        return {
            "tool_name": "search_events",
            "query": query,
            "results": results,
            "total_results": len(results)
        }

    def fetch_event_details(self, url: str, search_query: str) -> Dict[str, Any]:
        """
        MCP Tool: Fetch and extract event details from a webpage using AI

        Args:
            url: URL of the webpage
            search_query: Original search query for context

        Returns:
            List of extracted event information
        """
        content = fetcher.fetch_webpage_content(url)
        if not content:
            return {"tool_name": "fetch_event_details", "error": "Failed to fetch content"}

        events = fetcher.extract_event_info_with_ai(content, search_query)
        return {
            "tool_name": "fetch_event_details",
            "url": url,
            "events": events,
            "total_events": len(events)
        }

    def adjust_event_time(self, event_time: str, location: str) -> str:
        """
        MCP Tool: Adjust event time based on location timezone

        Args:
            event_time: Original time string
            location: Location/venue string

        Returns:
            Adjusted time string with timezone info
        """
        adjusted_time = fetcher.adjust_time_for_location(event_time, location)
        return {
            "tool_name": "adjust_event_time",
            "original_time": event_time,
            "location": location,
            "adjusted_time": adjusted_time
        }

    def send_to_webhook(self, json_file_path: str = "event_schedules.json") -> Dict[str, Any]:
        """
        MCP Tool: Send event schedules to Pipedream webhook

        Args:
            json_file_path: Path to the JSON file

        Returns:
            Success status and response info
        """
        from JsonSender import send_event_schedules_to_webhook
        success = send_event_schedules_to_webhook(json_file_path)
        return {
            "tool_name": "send_to_webhook",
            "file_path": json_file_path,
            "success": success,
            "message": "Event schedules sent to webhook" if success else "Failed to send to webhook"
        }

    def call_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """
        Call an MCP tool by name

        Args:
            tool_name: Name of the tool to call
            **kwargs: Tool parameters

        Returns:
            Tool execution result
        """
        if tool_name in self.tools:
            return self.tools[tool_name](**kwargs)
        else:
            return {"error": f"Tool '{tool_name}' not found"}

# Global MCP Server instance
mcp_server = MCPServer()

# Convenience functions for direct tool access
def search_events(query: str, num_results: int = 10) -> Dict[str, Any]:
    return mcp_server.search_events(query, num_results)

def fetch_event_details(url: str, search_query: str) -> Dict[str, Any]:
    return mcp_server.fetch_event_details(url, search_query)

def adjust_event_time(event_time: str, location: str) -> str:
    return mcp_server.adjust_event_time(event_time, location)

def send_to_webhook(json_file_path: str = "event_schedules.json") -> Dict[str, Any]:
    return mcp_server.send_to_webhook(json_file_path)

# MCP Server Startup (placeholder for future async implementation)
def start_mcp_server():
    """
    Start the MCP server (currently synchronous)
    """
    print("MCP Server started for ReminderBot")
    return mcp_server

if __name__ == "__main__":
    start_mcp_server()
