"""LLM provider interface for the debaters and the judge.

Providers, in order:
1. Ollama (default) — local model on this machine, no key needed.
   Model from OLLAMA_MODEL, default "llama3.2:3b" (the model this project
   was built against). Base URL from OLLAMA_HOST, default localhost:11434.
2. Anthropic — activates only when ANTHROPIC_API_KEY is set. The model is
   NOT defaulted: set ANTHROPIC_MODEL explicitly (no model name is guessed).

If no provider is reachable, generate() raises ProviderUnavailable — the API
returns 503 and the debate does not run. Fake LLM output is never produced.
"""
import os

from http_client import client as http_client


class ProviderUnavailable(RuntimeError):
    pass


def _ollama(prompt: str, system: str) -> str:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    model = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    try:
        resp = http_client(timeout=600.0, proxy=None).post(f"{host}/api/generate", json={
            "model": model,
            "system": system,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3, "num_predict": 1200},
        })
        resp.raise_for_status()
    except Exception as e:  # noqa: BLE001 - httpx errors + proxy errors alike
        raise ProviderUnavailable(f"ollama unreachable at {host}: {e}") from e
    return resp.json()["response"].strip()


def _anthropic(prompt: str, system: str) -> str:
    key = os.environ["ANTHROPIC_API_KEY"]
    model = os.environ.get("ANTHROPIC_MODEL")
    if not model:
        raise ProviderUnavailable("ANTHROPIC_MODEL is not set (no model name is guessed)")
    try:
        resp = http_client(timeout=120.0).post("https://api.anthropic.com/v1/messages", json={
            "model": model,
            "max_tokens": 1500,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }, headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
        resp.raise_for_status()
    except Exception as e:  # noqa: BLE001 - httpx errors + proxy errors alike
        raise ProviderUnavailable(f"anthropic request failed: {e}") from e
    return "".join(b.get("text", "") for b in resp.json()["content"] if b["type"] == "text").strip()


def generate(prompt: str, system: str) -> str:
    """Generate text from the active provider. Raises ProviderUnavailable."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return _anthropic(prompt, system)
    return _ollama(prompt, system)


def provider_name() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return f"anthropic:{os.environ.get('ANTHROPIC_MODEL', 'unset')}"
    return f"ollama:{os.environ.get('OLLAMA_MODEL', 'llama3.2:3b')}"
