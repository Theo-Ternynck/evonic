from dataclasses import dataclass
from typing import Optional

import httpx


@dataclass(frozen=True)
class CrawlResult:
    url: str
    status_code: int
    content_type: Optional[str]
    body: str


class Crawler:
    def __init__(self, user_agent: str, timeout_seconds: float = 20.0) -> None:
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds

    async def fetch(self, url: str) -> CrawlResult:
        headers = {"User-Agent": self.user_agent}
        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers) as client:
            response = await client.get(url)
        return CrawlResult(
            url=str(response.url),
            status_code=response.status_code,
            content_type=response.headers.get("content-type"),
            body=response.text,
        )
