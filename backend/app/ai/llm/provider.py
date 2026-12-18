from abc import ABC, abstractmethod

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import redact_sensitive_text

logger = get_logger(__name__)


class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str) -> str: ...


class LocalGroundedLLMProvider(LLMProvider):
    """
    Deterministic, zero-hallucination synthesis provider for local/offline operation.
    Synthesizes structured answers exclusively from verified prompt context blocks.
    """

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        # Extract verified context lines from structured prompt sections
        lines = [ln.strip() for ln in user_prompt.splitlines() if ln.strip()]
        evidence_lines: list[str] = []
        in_context = False
        for ln in lines:
            if ln.startswith("=== VERIFIED"):
                in_context = True
                continue
            if ln.startswith("=== USER QUESTION"):
                in_context = False
                continue
            if in_context:
                evidence_lines.append(ln)

        if not evidence_lines:
            return (
                "No verified enterprise documents or SAP operational records matched your query. "
                "Please upload relevant SOPs/manuals or refine your search parameters."
            )

        summary_bullets = "\n".join(f"- {ln}" for ln in evidence_lines[:8])
        return (
            "### Verified Industrial Intelligence Summary\n\n"
            f"Based on the retrieved enterprise records and operational context:\n\n"
            f"{summary_bullets}\n\n"
            "_Note: Generated using the local grounded synthesis engine (`local_rule`). "
            "Configure `LLM_PROVIDER=ollama` or `openai` for full generative synthesis._"
        )


class OllamaLLMProvider(LLMProvider):
    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                content = resp.json().get("message", {}).get("content", "")
                return redact_sensitive_text(content)
        except Exception as exc:
            logger.warning("ollama_fallback_triggered", error=type(exc).__name__)
            return await LocalGroundedLLMProvider().generate(system_prompt, user_prompt)


class OpenAICompatibleLLMProvider(LLMProvider):
    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            logger.warning("openai_api_key_missing_falling_back_to_local")
            return await LocalGroundedLLMProvider().generate(system_prompt, user_prompt)
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "temperature": 0.1,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return redact_sensitive_text(content)
        except Exception as exc:
            logger.warning("openai_fallback_triggered", error=type(exc).__name__)
            return await LocalGroundedLLMProvider().generate(system_prompt, user_prompt)


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "ollama":
        return OllamaLLMProvider(settings.ollama_base_url, settings.llm_model)
    if settings.llm_provider == "openai":
        return OpenAICompatibleLLMProvider(
            settings.openai_base_url, settings.openai_api_key, settings.openai_model
        )
    return LocalGroundedLLMProvider()
