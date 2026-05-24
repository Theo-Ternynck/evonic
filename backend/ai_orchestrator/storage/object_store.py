class ObjectStore:
    """Boundary for raw HTML, PDF, image, and snapshot storage."""

    async def healthcheck(self) -> bool:
        return True

