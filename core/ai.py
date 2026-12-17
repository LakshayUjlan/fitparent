"""One place for every Gemini call in the project.

Before this, each view built its own client with a hard-coded model name
(some on gemini-2.0-flash, which Google shut down in June 2026) and swallowed
every exception, so the app quietly served the same fallback workout forever.
"""
import json
import logging

from django.conf import settings

log = logging.getLogger('fitparent.ai')

_client = None


class AIUnavailable(Exception):
    """Raised when the AI call can't produce a usable answer."""


def _get_client():
    global _client
    if _client is None:
        if not settings.GEMINI_API_KEY:
            raise AIUnavailable('GEMINI_API_KEY is not set in .env')
        from google import genai
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def _strip_fences(text: str) -> str:
    text = (text or '').strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[1] if '\n' in text else ''
        if text.rstrip().endswith('```'):
            text = text.rstrip()[:-3]
    return text.strip()


def generate_text(prompt: str) -> str:
    try:
        resp = _get_client().models.generate_content(
            model=settings.GEMINI_MODEL, contents=prompt
        )
        text = (resp.text or '').strip()
        if not text:
            raise AIUnavailable('empty response')
        return text
    except AIUnavailable:
        raise
    except Exception as e:  # network, quota, bad model name...
        log.warning('Gemini text call failed (model=%s): %s', settings.GEMINI_MODEL, e)
        raise AIUnavailable(str(e)) from e


def generate_json(prompt: str):
    """Ask for JSON and parse it. Raises AIUnavailable on any failure."""
    try:
        from google.genai import types
        resp = _get_client().models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type='application/json'),
        )
        return json.loads(_strip_fences(resp.text))
    except AIUnavailable:
        raise
    except Exception as e:
        log.warning('Gemini JSON call failed (model=%s): %s', settings.GEMINI_MODEL, e)
        raise AIUnavailable(str(e)) from e
