#!/usr/bin/env python3
"""
Test script to verify API keys and functionality
"""

import os
from dotenv import load_dotenv
from serpapi import search
import requests

def test_serpapi_key(api_key: str) -> bool:
    """Test SerpAPI key with a simple search"""
    try:
        params = {
            "engine": "google",
            "q": "test",
            "api_key": api_key,
            "num": 1
        }
        data = search(params)
        return "organic_results" in data
    except Exception as e:
        print(f"SerpAPI test failed: {e}")
        return False

def test_deepseek_key(api_key: str) -> bool:
    """Test DeepSeek API key with a simple request"""
    try:
        payload = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": "Hello"}],
            "max_tokens": 10
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        response = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            json=payload,
            headers=headers,
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        print(f"DeepSeek API test failed: {e}")
        return False

def main():
    """Main test function"""
    print("Loading environment variables...")
    load_dotenv()

    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    serpapi_key = os.getenv("SERPAPI_KEY")

    print(f"DEEPSEEK_API_KEY: {'Found' if deepseek_key else 'Not found'}")
    print(f"SERPAPI_KEY: {'Found' if serpapi_key else 'Not found'}")

    if deepseek_key:
        print("\nTesting DeepSeek API...")
        deepseek_ok = test_deepseek_key(deepseek_key)
        print(f"DeepSeek API: {'OK' if deepseek_ok else 'FAILED'}")
    else:
        print("Skipping DeepSeek API test - key not found")

    if serpapi_key:
        print("\nTesting SerpAPI...")
        serpapi_ok = test_serpapi_key(serpapi_key)
        print(f"SerpAPI: {'OK' if serpapi_ok else 'FAILED'}")
    else:
        print("Skipping SerpAPI test - key not found")

    print("\n=== .env file content check ===")
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.exists(env_path):
        print(f".env file exists at: {env_path}")
        with open(env_path, 'r') as f:
            content = f.read()
            lines = content.strip().split('\n')
            for line in lines:
                if '=' in line and not line.startswith('#'):
                    key = line.split('=')[0].strip()
                    print(f"Found key: {key}")
    else:
        print(f".env file NOT found at: {env_path}")

if __name__ == "__main__":
    main()
