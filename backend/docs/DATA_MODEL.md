# Data Model

## Core Entities

- Company
- Product
- Ingredient
- AdditiveCategory
- Country
- Certification
- RegulatoryRecord
- Distributor
- Document
- Source
- Relationship
- Scenario
- PartnerScore
- BriefingPackage

## Core Relationships

- Company PRODUCES Product
- Product CONTAINS Ingredient
- Ingredient BELONGS_TO AdditiveCategory
- Company CERTIFIED_BY Certification
- Company LOCATED_IN Country
- Company SELLS_IN Country
- Company WORKS_WITH Company
- Company DISTRIBUTES_THROUGH Distributor
- Product REGISTERED_IN RegulatoryRecord
- Document EVIDENCES Entity
- Source MENTIONS Entity

## Storage Mapping

- PostgreSQL: canonical entities, scenarios, scores, audit records
- Neo4j: graph relationships and network visualization
- Qdrant: semantic retrieval over source snippets and documents
- MinIO: raw HTML, PDFs, labels, screenshots, extracted files
- Redis: job state, short-lived cache, async coordination

