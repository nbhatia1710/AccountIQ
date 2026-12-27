import httpx
from app.ai.providers.base import AIResponse, BaseAIProvider
from app.config import settings


class OpenAICompatibleProvider(BaseAIProvider):
    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None):
        self.base_url = (base_url or settings.LIVE_AI_BASE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else settings.LIVE_AI_API_KEY
        self.model = model or settings.LIVE_AI_MODEL

    async def check_availability(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "LIVE_AI_API_KEY is not configured. Configure it in .env or use Demo Mode."
        return True, f"Live AI configured for {self.base_url} ({self.model})"

    async def generate_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> AIResponse:
        if not self.api_key:
            raise RuntimeError("LIVE_AI_API_KEY is not configured.")
        async with httpx.AsyncClient(timeout=settings.LIVE_AI_TIMEOUT_SECONDS) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "max_tokens": max_tokens,
                    "temperature": 0.2,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return AIResponse(
                content=content,
                provider="live_openai",
                model=self.model,
                input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"),
                estimated_cost_usd=None,
            )
