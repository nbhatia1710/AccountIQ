from app.config import settings


class BudgetExceededError(Exception):
    pass


class BudgetManager:
    def __init__(
        self,
        max_requests_per_job: int | None = None,
        max_requests_per_session: int | None = None,
        cost_limit_usd: float | None = None,
    ):
        self.max_requests_per_job = max_requests_per_job or settings.LIVE_AI_MAX_REQUESTS_PER_JOB
        self.max_requests_per_session = max_requests_per_session or settings.LIVE_AI_MAX_REQUESTS_PER_SESSION
        self.cost_limit_usd = cost_limit_usd if cost_limit_usd is not None else settings.LIVE_AI_COST_LIMIT_USD
        self.session_requests = 0
        self.session_cost_usd = 0.0

    def check_and_consume(self, job_requests: int = 0, estimated_cost: float = 0.0) -> None:
        if job_requests >= self.max_requests_per_job:
            raise BudgetExceededError(f"Job request budget ({self.max_requests_per_job}) exceeded.")
        if self.session_requests >= self.max_requests_per_session:
            raise BudgetExceededError(f"Session request budget ({self.max_requests_per_session}) exceeded.")
        if self.session_cost_usd + estimated_cost > self.cost_limit_usd:
            raise BudgetExceededError(f"Session cost limit (${self.cost_limit_usd:.2f}) exceeded.")
        self.session_requests += 1
        self.session_cost_usd += estimated_cost
