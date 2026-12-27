import json
from app.ai.providers.base import AIResponse, BaseAIProvider


class DemoAIProvider(BaseAIProvider):
    """Deterministic offline provider for Demo Mode."""

    async def check_availability(self) -> tuple[bool, str]:
        return True, "Demo offline provider is always available."

    async def generate_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> AIResponse:
        payload = {
            "mode": "demo_deterministic",
            "status": "ok",
            "summary": "Generated deterministically in Offline Demo Mode without external API calls.",
        }
        return AIResponse(
            content=json.dumps(payload),
            provider="demo",
            model="deterministic-offline-v1",
            input_tokens=0,
            output_tokens=0,
            estimated_cost_usd=0.0,
        )
