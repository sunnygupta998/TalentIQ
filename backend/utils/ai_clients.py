"""
Centralized AI client factories for the AI Interview System.
Provides consistent Gemini and Groq client initialization
used by resume analysis, test generation, and interview modules.
"""

import google.generativeai as genai
from groq import Groq
from flask import current_app


def get_gemini_model():
    """
    Returns a configured Gemini GenerativeModel, or None if the API key is missing.
    Uses the gemini-3.6-flash model for all quality-critical functions.
    """
    api_key = current_app.config.get('GEMINI_API_KEY')
    if not api_key:
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel('gemini-3.6-flash')


def get_groq_client():
    """
    Returns a configured Groq client, or None if the API key is missing.
    Used for ultra-fast real-time interview functions and as a fallback.
    """
    api_key = current_app.config.get('GROQ_API_KEY')
    if not api_key:
        return None
    return Groq(api_key=api_key)
