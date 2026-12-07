import os
import json


def ai_available():
    """True if an API key or a local Ollama model has been set."""
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("FLASHGENIUS_OLLAMA_MODEL"))


def ai_name():
    if os.getenv("ANTHROPIC_API_KEY"):
        return "Claude API"
    if os.getenv("FLASHGENIUS_OLLAMA_MODEL"):
        return "Local Ollama"
    return "Rule-based"


def ollama_running():
    """True if the Ollama program is running on this computer."""
    try:
        import requests
        requests.get("http://localhost:11434", timeout=2)
        return True
    except Exception:
        return False


def ollama_models():
    """Names of the models installed in Ollama, e.g. ['llama3.1:latest']. Empty if Ollama is off."""
    try:
        import requests
        reply = requests.get("http://localhost:11434/api/tags", timeout=2)
        return [model["name"] for model in reply.json().get("models", [])]
    except Exception:
        return []


def ask_ai(prompt):
    """Send a prompt to the AI and return its text answer (None if it fails)."""
    try:
        if os.getenv("ANTHROPIC_API_KEY"):
            import anthropic
            client = anthropic.Anthropic()
            reply = client.messages.create(
                model=os.getenv("FLASHGENIUS_MODEL", "claude-sonnet-5-5"),
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}],
            )
            return reply.content[0].text
        import requests                                   # local Ollama server
        reply = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": os.getenv("FLASHGENIUS_OLLAMA_MODEL"),
                  "prompt": prompt,
                  "stream": False,
                  "format": "json",                       # force a valid JSON answer
                  "options": {"num_ctx": 8192}},          # allow longer prompts (default is small)
            timeout=300,
        )
        return reply.json()["response"]
    except Exception:
        return None


def ask_json(prompt):
    """Ask the AI and parse its answer as JSON (a list or a dict). None if it fails."""
    reply = ask_ai(prompt)
    if not reply:
        return None
    starts = [i for i in (reply.find("{"), reply.find("[")) if i != -1]
    end = max(reply.rfind("}"), reply.rfind("]"))
    if not starts or end == -1:
        return None
    try:
        return json.loads(reply[min(starts):end + 1])
    except Exception:
        return None
