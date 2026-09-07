"""
WFM Grounded AI Provider Abstraction
====================================
Unified client for Ollama, OpenAI-compatible APIs, and NoOp/extractive fallback.
Enforces zero mandatory external SDKs (uses standard library urllib) and resilient error handling.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Mapping, Protocol


class LLMProviderError(Exception):
    """Base error for LLM provider failures."""
    pass


class LLMProviderNotConfiguredError(LLMProviderError):
    """Raised when LLM provider is set to 'none' or unconfigured."""
    pass


class LLMProvider(Protocol):
    """Protocol defining the interface for grounded LLM text generation."""
    name: str

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> str:
        ...


class NoOpProvider:
    """Default provider when LLM synthesis is disabled or unconfigured."""
    name = "none"

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> str:
        raise LLMProviderNotConfiguredError("No LLM provider is configured (WFM_LLM_PROVIDER=none).")


class OpenAICompatibleProvider:
    """Client for OpenAI-compatible chat completion APIs (OpenAI, vLLM, LiteLLM, etc.)."""
    name = "openai_compatible"

    def __init__(
        self,
        endpoint: str = "https://api.openai.com/v1/chat/completions",
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        timeout: float = 15.0,
    ):
        self.endpoint = endpoint.strip()
        self.model = model.strip()
        self.api_key = api_key.strip() if api_key else None
        self.timeout = float(timeout)
        if not self.endpoint:
            raise LLMProviderError("OpenAI-compatible endpoint must be specified.")
        if not self.model:
            raise LLMProviderError("OpenAI-compatible model name must be specified.")

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> str:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "WFM-KnowledgeBank/24.0.0",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": max(0.0, min(float(temperature), 2.0)),
            "max_tokens": int(max_tokens),
        }

        req = urllib.request.Request(
            url=self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
                parsed = json.loads(body)
                choices = parsed.get("choices", [])
                if not choices:
                    raise LLMProviderError("OpenAI-compatible response contained no choices.")
                content = choices[0].get("message", {}).get("content", "")
                return str(content or "").strip()
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise LLMProviderError(f"HTTP error {exc.code} from LLM endpoint: {err_body}") from exc
        except urllib.error.URLError as exc:
            raise LLMProviderError(f"Network error connecting to LLM endpoint: {exc.reason}") from exc
        except Exception as exc:
            raise LLMProviderError(f"Unexpected error communicating with LLM endpoint: {exc}") from exc


class OllamaProvider:
    """Client for local Ollama API (/api/chat or /api/generate)."""
    name = "ollama"

    def __init__(
        self,
        endpoint: str = "http://localhost:11434/api/chat",
        model: str = "llama3.2",
        timeout: float = 15.0,
    ):
        self.endpoint = endpoint.strip()
        self.model = model.strip()
        self.timeout = float(timeout)
        if not self.endpoint:
            raise LLMProviderError("Ollama endpoint must be specified.")
        if not self.model:
            raise LLMProviderError("Ollama model name must be specified.")

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> str:
        is_chat_api = "/chat" in self.endpoint

        if is_chat_api:
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "options": {
                    "temperature": max(0.0, min(float(temperature), 2.0)),
                    "num_predict": int(max_tokens),
                },
            }
        else:
            payload = {
                "model": self.model,
                "system": system_prompt,
                "prompt": user_prompt,
                "stream": False,
                "options": {
                    "temperature": max(0.0, min(float(temperature), 2.0)),
                    "num_predict": int(max_tokens),
                },
            }

        headers = {
            "Content-Type": "application/json",
            "User-Agent": "WFM-KnowledgeBank/24.0.0",
        }

        req = urllib.request.Request(
            url=self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
                parsed = json.loads(body)
                if is_chat_api:
                    content = parsed.get("message", {}).get("content", "")
                else:
                    content = parsed.get("response", "")
                return str(content or "").strip()
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise LLMProviderError(f"HTTP error {exc.code} from Ollama: {err_body}") from exc
        except urllib.error.URLError as exc:
            raise LLMProviderError(f"Network error connecting to Ollama at {self.endpoint}: {exc.reason}") from exc
        except Exception as exc:
            raise LLMProviderError(f"Unexpected error communicating with Ollama: {exc}") from exc


def get_llm_provider_from_env() -> LLMProvider:
    """Factory creating configured LLM provider from environment variables."""
    provider_name = os.environ.get("WFM_LLM_PROVIDER", "none").strip().casefold()
    timeout = float(os.environ.get("WFM_LLM_TIMEOUT", "15.0"))

    if provider_name in {"none", ""}:
        return NoOpProvider()

    if provider_name == "ollama":
        endpoint = os.environ.get("WFM_LLM_ENDPOINT", "http://localhost:11434/api/chat")
        model = os.environ.get("WFM_LLM_MODEL", "llama3.2")
        return OllamaProvider(endpoint=endpoint, model=model, timeout=timeout)

    if provider_name in {"openai", "openai_compatible", "openai-compatible"}:
        endpoint = os.environ.get("WFM_LLM_ENDPOINT", "https://api.openai.com/v1/chat/completions")
        model = os.environ.get("WFM_LLM_MODEL", "gpt-4o-mini")
        api_key = os.environ.get("WFM_LLM_API_KEY")
        return OpenAICompatibleProvider(endpoint=endpoint, model=model, api_key=api_key, timeout=timeout)

    raise LLMProviderError(f"Unsupported WFM_LLM_PROVIDER '{provider_name}'. Must be 'none', 'ollama', or 'openai_compatible'.")
