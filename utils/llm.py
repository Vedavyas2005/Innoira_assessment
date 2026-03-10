"""
utils/llm.py
Groq LLM client wrapper.
Provides a simple call_llm() function used by all agents.
"""

import os
from groq import Groq
from typing import Optional


# Default model — llama-3.3-70b is fast, smart, and free on Groq
DEFAULT_MODEL = "llama-3.3-70b-versatile"


def call_llm(
    prompt: str,
    system: str = "You are a helpful AI assistant.",
    model: str = DEFAULT_MODEL,
    temperature: float = 0.2,
    max_tokens: int = 4096,
) -> str:
    """
    Call Groq LLM and return the text response.

    Args:
        prompt: User message / instruction.
        system: System prompt to set agent behavior.
        model: Groq model ID.
        temperature: 0.0 = deterministic, 1.0 = creative.
        max_tokens: Max output tokens.

    Returns:
        str: The model's text response.

    Raises:
        RuntimeError: If GROQ_API_KEY is missing or API call fails.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set in environment variables.")

    client = Groq(api_key=api_key)

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        raise RuntimeError(f"Groq API call failed: {str(e)}")