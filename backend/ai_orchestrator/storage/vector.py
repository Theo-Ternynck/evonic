import hashlib
import uuid
from typing import List, Optional

from ai_orchestrator.domain import Phase1Dataset


class HashEmbeddingService:
    """Deterministic MVP embedding.

    This keeps the Qdrant write path real without requiring an external model in
    Phase 1. Replace with a semantic embedding model before production search.
    """

    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def embed(self, text: str) -> List[float]:
        vector = [0.0] * self.dimensions
        tokens = [token for token in text.casefold().split() if token]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        norm = sum(value * value for value in vector) ** 0.5
        if norm == 0:
            return vector
        return [value / norm for value in vector]


class VectorRepository:
    """Qdrant repository for Phase 1 searchable source payloads."""

    def __init__(
        self,
        url: str,
        collection_name: str = "phase1_market_index",
        embedding_service: Optional[HashEmbeddingService] = None,
    ) -> None:
        self.url = url
        self.collection_name = collection_name
        self.embedding_service = embedding_service or HashEmbeddingService()

    def write_phase1_dataset(self, dataset: Phase1Dataset) -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.http import models

        client = QdrantClient(url=self.url)
        self._ensure_collection(client, models)
        points = []

        for site in dataset.source_sites:
            text = " ".join(
                part
                for part in [site.url, site.sector, site.region, site.language, site.source_type]
                if part
            )
            points.append(
                self._point(
                    models,
                    point_key=f"source:{site.url}",
                    text=text,
                    payload={"kind": "source_site", **site.model_dump()},
                )
            )

        for company in dataset.companies:
            text = " ".join(
                part
                for part in [
                    company.name,
                    company.country,
                    company.city,
                    company.site_type,
                    " ".join(company.certificate_keys),
                ]
                if part
            )
            points.append(
                self._point(
                    models,
                    point_key=f"company:{company.company_id}",
                    text=text,
                    payload={"kind": "company", **company.model_dump()},
                )
            )

        for ingredient in dataset.ingredients:
            text = " ".join(
                part
                for part in [
                    ingredient.name,
                    ingredient.category.value,
                    ingredient.production_method,
                ]
                if part
            )
            payload = ingredient.model_dump()
            payload["category"] = ingredient.category.value
            points.append(
                self._point(
                    models,
                    point_key=f"ingredient:{ingredient.ingredient_id}",
                    text=text,
                    payload={"kind": "ingredient", **payload},
                )
            )

        if points:
            client.upsert(collection_name=self.collection_name, points=points)

    def _ensure_collection(self, client: object, models: object) -> None:
        existing = {collection.name for collection in client.get_collections().collections}
        if self.collection_name in existing:
            return
        client.create_collection(
            collection_name=self.collection_name,
            vectors_config=models.VectorParams(
                size=self.embedding_service.dimensions,
                distance=models.Distance.COSINE,
            ),
        )

    def _point(self, models: object, *, point_key: str, text: str, payload: dict) -> object:
        point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, point_key))
        return models.PointStruct(
            id=point_id,
            vector=self.embedding_service.embed(text),
            payload={**payload, "index_text": text},
        )

    def healthcheck(self) -> bool:
        from qdrant_client import QdrantClient

        client = QdrantClient(url=self.url)
        client.get_collections()
        return True
