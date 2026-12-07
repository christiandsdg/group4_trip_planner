"""Shared helper for AI summaries.

Our own code computes every number; the AI only describes them in plain language.
"""

import os

from fastapi import HTTPException, status
from openai import OpenAI, OpenAIError

INSTRUCTIONS = (
    "You summarize the finances of a group trip for the people on it. "
    "Use only the numbers you are given; never invent or recalculate them. "
    "Answer in at most four short sentences of plain English. Amounts are in EUR."
    "Answer in at most four short sentences of plain English. Amounts are in EUR. "
    "Write one short paragraph, never a list or bullet points."
)


def summarize(data: str) -> str:
    """A short plain-language summary of the given trip data, written by the AI.

    Raises a 503 if the AI isn't configured, and a 502 if the AI service fails,
    so the endpoints calling this never crash with an unclear error.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("OPENAI_MODEL")
    if not api_key or not model:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "AI summary is not configured"
        )

    client = OpenAI(api_key=api_key)
    try:
        response = client.responses.create(
            model=model, instructions=INSTRUCTIONS, input=data
        )
    except OpenAIError as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "The AI service failed, try again later"
        ) from exc
    return response.output_text