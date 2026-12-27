import httpx
from app.ai.providers.base import AIResponse, BaseAIProvider
from app.config import settings


class OllamaAIProvider(BaseAIProvider):
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL

    async def check_availability(self) -> tuple[bool, str]:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                return True, f"Ollama available at {self.base_url}"
        except Exception as exc:
            return False, f"Ollama unavailable at {self.base_url}: {exc}. Switch to Demo Mode or start Ollama."

    async def generate_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> AIResponse:
        async with httpx.AsyncClient(timeout=settings.OLLAMA_TIMEOUT_SECONDS) as client:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "format": "json",
                    "stream": False,
                    "options": {"num_predict": max_tokens},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data.get("message", {}).get("content", "{}")
            return AIResponse(
                content=content,
                provider="local_ollama",
                model=self.model,
                input_tokens=data.get("prompt_eval_count"),
                output_tokens=data.get("eval_count"),
                estimated_cost_usd=0.0,
            )
