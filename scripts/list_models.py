#!/usr/bin/env python3
"""List available models"""
import asyncio
from google import genai

API_KEY = "AIzaSyA920OiXX9-9NPOPT-lXvvNo53M6S6UJLA"

async def list_models():
    print("Available models in v1beta (default):")
    client = genai.Client(api_key=API_KEY)
    models = await client.aio.models.list()
    for model in models:
        print(f"  - {model.name}")

if __name__ == "__main__":
    asyncio.run(list_models())
