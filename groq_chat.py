"""Server-only Groq client. No patient database or browser profile access."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.1-8b-instant"
SYSTEM_PROMPT = (
    "You are Ayush Health Lab's educational AI assistant. Help with the local "
    "dashboard, AVL trees, hash tables, SQLite, algorithms and educational "
    "software questions. Give concise, clear answers. Patient-ID searches "
    "must use the local dashboard (for example Search patient 25). You have "
    "no access to patient records, images, or live benchmark measurements. "
    "Never invent records or results. Case labels represent recorded admission "
    "types, not clinical severity. Do not diagnose, prescribe, interpret "
    "individual health records, or provide clinical triage. For medical "
    "questions, advise consulting a qualified clinician. Do not ask for "
    "identifying or private patient information."
)

def configured():
    return bool(os.environ.get("GROQ_API_KEY", "").strip())

def model():
    return os.environ.get("GROQ_MODEL", "").strip() or DEFAULT_MODEL

class ChatError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status

def answer(message):
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        raise ChatError(503, "Groq is not configured. Restart the launcher and enter your API key, or use Local mode.")
    payload = {
        "model": model(),
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": message}],
        "max_completion_tokens": 350,
        "temperature": 0.4,
    }
    request = Request(ENDPOINT, data=json.dumps(payload).encode("utf-8"),
                      headers={"Authorization": "Bearer " + key,
                               "Content-Type": "application/json"},
                      method="POST")
    try:
        with urlopen(request, timeout=25) as response:
            data = json.loads(response.read(256_000))
        reply = data["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Empty reply")
        return reply.strip()
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise ChatError(502, "Groq rejected the API key. Restart and enter a valid key.") from None
        if exc.code == 429:
            raise ChatError(429, "Groq rate limit reached. Please try again shortly.") from None
        raise ChatError(502, "Groq could not complete the request. Check your model or try again.") from None
    except (URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError):
        raise ChatError(502, "Groq is temporarily unavailable. Check your internet connection or use Local mode.") from None
