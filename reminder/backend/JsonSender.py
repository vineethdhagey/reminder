import json
import requests
from typing import Dict, Any, Optional

class JsonSender:
    """
    Class for sending JSON data to webhooks
    """

    @staticmethod
    def send_json_to_webhook(json_data: Dict[str, Any], webhook_url: str) -> bool:
        """
        Send JSON data to a webhook URL via POST request

        Args:
            json_data: Dictionary containing the JSON data to send
            webhook_url: The webhook URL to send the data to

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            headers = {
                'Content-Type': 'application/json'
            }

            response = requests.post(
                webhook_url,
                json=json_data,
                headers=headers,
                timeout=30
            )

            response.raise_for_status()  # Raise exception for bad status codes

            print(f"Successfully sent JSON data to webhook: {webhook_url}")
            print(f"Response status: {response.status_code}")
            print(f"Response: {response.text}")

            return True

        except requests.exceptions.RequestException as e:
            print(f"Error sending JSON to webhook {webhook_url}: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error: {e}")
            return False

    @staticmethod
    def send_event_schedules_to_webhook(json_file_path: str = "event_schedules.json",
                                       webhook_url: str = "https://eowwhnp48b2ibic.m.pipedream.net") -> bool:
        """
        Load event schedules JSON file and send to webhook

        Args:
            json_file_path: Path to the JSON file (default: event_schedules.json)
            webhook_url: The webhook URL to send the data to

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Load JSON data from file
            with open(json_file_path, 'r', encoding='utf-8') as f:
                json_data = json.load(f)

            print(f"Loaded JSON data from {json_file_path}")
            print(f"Sending {len(json_data.get('all_events', []))} events to webhook...")

            # Send to webhook
            return JsonSender.send_json_to_webhook(json_data, webhook_url)

        except FileNotFoundError:
            print(f"Error: JSON file not found at {json_file_path}")
            return False
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON file: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error loading JSON: {e}")
            return False

# Convenience function for easy usage
def send_json_to_webhook(json_data: Dict[str, Any], webhook_url: str) -> bool:
    """
    Convenience function to send JSON data to webhook
    """
    return JsonSender.send_json_to_webhook(json_data, webhook_url)

def send_event_schedules_to_webhook(json_file_path: str = "event_schedules.json",
                                   webhook_url: str = "https://eowwhnp48b2ibic.m.pipedream.net") -> bool:
    """
    Convenience function to send event schedules JSON to webhook
    """
    return JsonSender.send_event_schedules_to_webhook(json_file_path, webhook_url)

# Example usage:
if __name__ == "__main__":
    # Send the generated event_schedules.json to the webhook
    success = send_event_schedules_to_webhook()
    if success:
        print("Event schedules sent successfully!")
    else:
        print("Failed to send event schedules.")
