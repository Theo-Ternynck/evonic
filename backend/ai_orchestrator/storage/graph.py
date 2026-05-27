from ai_orchestrator.domain import Phase1Dataset


class GraphRepository:
    """Neo4j repository for the market relationship graph."""

    def __init__(self, uri: str, user: str, password: str) -> None:
        self.uri = uri
        self.user = user
        self.password = password

    def write_phase1_dataset(self, dataset: Phase1Dataset) -> None:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        try:
            with driver.session() as session:
                self._setup_constraints(session)
                for site in dataset.source_sites:
                    session.run(
                        """
                        MERGE (s:SourceSite {url: $url})
                        SET s.sector = $sector,
                            s.region = $region,
                            s.language = $language,
                            s.source_type = $source_type
                        """,
                        site.model_dump(),
                    )
                for company in dataset.companies:
                    session.run(
                        """
                        MERGE (c:Company {company_id: $company_id})
                        SET c.name = $name,
                            c.country = $country,
                            c.city = $city,
                            c.site_type = $site_type,
                            c.certificate_keys = $certificate_keys,
                            c.certificate_urls = $certificate_urls
                        FOREACH (_ IN CASE WHEN $country IS NULL THEN [] ELSE [1] END |
                            MERGE (country:Country {name: $country})
                            MERGE (c)-[:LOCATED_IN]->(country)
                        )
                        """,
                        company.model_dump(),
                    )
                for ingredient in dataset.ingredients:
                    payload = ingredient.model_dump()
                    payload["category"] = ingredient.category.value
                    session.run(
                        """
                        MERGE (i:Ingredient {ingredient_id: $ingredient_id})
                        SET i.name = $name,
                            i.category = $category,
                            i.production_method = $production_method
                        MERGE (cat:AdditiveCategory {name: $category})
                        MERGE (i)-[:BELONGS_TO]->(cat)
                        """,
                        payload,
                    )
                for relationship in dataset.relationships:
                    session.run(
                        """
                        MATCH (c:Company {company_id: $company_id})
                        MATCH (i:Ingredient {ingredient_id: $ingredient_id})
                        MERGE (cert:Certification {secondary_key: $secondary_key})
                        SET cert.primary_key = $primary_key,
                            cert.certificate_url = $certificate_url,
                            cert.source = $evidence_source
                        MERGE (c)-[:CERTIFIED_BY]->(cert)
                        MERGE (c)-[r:CAN_SUPPLY]->(i)
                        SET r.primary_key = $primary_key,
                            r.secondary_key = $secondary_key,
                            r.certificate_url = $certificate_url,
                            r.evidence_source = $evidence_source
                        """,
                        relationship.model_dump(),
                    )
        finally:
            driver.close()

    def _setup_constraints(self, session: object) -> None:
        constraints = [
            "CREATE CONSTRAINT source_url IF NOT EXISTS FOR (s:SourceSite) REQUIRE s.url IS UNIQUE",
            (
                "CREATE CONSTRAINT company_id IF NOT EXISTS "
                "FOR (c:Company) REQUIRE c.company_id IS UNIQUE"
            ),
            (
                "CREATE CONSTRAINT ingredient_id IF NOT EXISTS "
                "FOR (i:Ingredient) REQUIRE i.ingredient_id IS UNIQUE"
            ),
            (
                "CREATE CONSTRAINT certification_key IF NOT EXISTS "
                "FOR (c:Certification) REQUIRE c.secondary_key IS UNIQUE"
            ),
            "CREATE CONSTRAINT country_name IF NOT EXISTS FOR (c:Country) REQUIRE c.name IS UNIQUE",
            (
                "CREATE CONSTRAINT category_name IF NOT EXISTS "
                "FOR (c:AdditiveCategory) REQUIRE c.name IS UNIQUE"
            ),
        ]
        for statement in constraints:
            session.run(statement)

    def healthcheck(self) -> bool:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        try:
            with driver.session() as session:
                return bool(session.run("RETURN 1 AS ok").single()["ok"])
        finally:
            driver.close()
