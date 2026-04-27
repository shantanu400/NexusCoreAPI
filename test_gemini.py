#!/usr/bin/env python3
"""Quick test script to debug Gemini client"""
import asyncio
from google import genai
from google.genai import types as genai_types

API_KEY = "AIzaSyA920OiXX9-9NPOPT-lXvvNo53M6S6UJLA"
MODEL = "gemini-2.0-flash"

async def test_gemini():
    print("🔧 Testing Gemini Client...")
    print(f"✓ API Key: {API_KEY[:20]}...")
    print(f"✓ Model: {MODEL}")
    
    try:
        # Init client (let SDK choose default API version)
        print("\n1. Creating client...")
        client = genai.Client(api_key=API_KEY)
        print("✅ Client created")
        
        # Try async call
        print("\n2. Making async API call...")
        response = await client.aio.models.generate_content(
            model=MODEL,
            contents="Hello, what is AI?",
            config=genai_types.GenerateContentConfig(
                systemInstruction="You are helpful.",
                maxOutputTokens=100,
                temperature=0.7,
            ),
        )
        print("✅ Response received!")
        print(f"Content: {response.text[:100]}...")
        print(f"Tokens: {getattr(response.usage_metadata, 'total_token_count', 0)}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"Type: {type(e).__name__}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_gemini())

