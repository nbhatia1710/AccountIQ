from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class AIResponse:
    content: str
    provider: str
    model: str
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    estimated_cost_usd: Optional[float] = None


class BaseAIProvider(ABC):
    @abstractmethod
    async def check_availability(self) -> tuple[bool, str]:
        pass

    @abstractmethod
    async def generate_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> AIResponse:
        pass
