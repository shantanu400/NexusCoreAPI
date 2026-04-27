#!/usr/bin/env python3
"""Check genai.Client signature"""
import inspect
from google import genai

print("genai.Client signature:")
print(inspect.signature(genai.Client))
print("\nDocstring:")
print(genai.Client.__doc__)
