from typing import Optional, Set
from urllib.parse import urlparse


class SourcePolicy:
    def __init__(self, allowed_domains: Optional[Set[str]] = None) -> None:
        self.allowed_domains = allowed_domains or set()

    def is_allowed(self, url: str) -> bool:
        if not self.allowed_domains:
            return True
        hostname = urlparse(url).hostname or ""
        return hostname in self.allowed_domains
