from ai_orchestrator.domain import Phase1Dataset


class PostgresRepository:
    """PostgreSQL source-of-truth repository for canonical Phase 1 records."""

    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def setup_schema(self) -> None:
        import psycopg

        with psycopg.connect(self.dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS source_sites (
                        url TEXT PRIMARY KEY,
                        sector TEXT,
                        region TEXT,
                        language TEXT,
                        source_type TEXT NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS companies (
                        company_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        country TEXT,
                        city TEXT,
                        site_type TEXT,
                        certificate_keys TEXT[] NOT NULL DEFAULT '{}',
                        certificate_urls TEXT[] NOT NULL DEFAULT '{}',
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ingredients (
                        ingredient_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        production_method TEXT,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS certification_relationships (
                        company_id TEXT NOT NULL REFERENCES companies(company_id),
                        ingredient_id TEXT NOT NULL REFERENCES ingredients(ingredient_id),
                        primary_key TEXT NOT NULL,
                        secondary_key TEXT NOT NULL,
                        certificate_url TEXT,
                        evidence_source TEXT NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        PRIMARY KEY (company_id, ingredient_id, primary_key, secondary_key)
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_companies_country ON companies(country)
                    """
                )
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_ingredients_category ON ingredients(category)
                    """
                )
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_relationships_company
                    ON certification_relationships(company_id)
                    """
                )
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_relationships_ingredient
                    ON certification_relationships(ingredient_id)
                    """
                )
            conn.commit()

    def write_phase1_dataset(self, dataset: Phase1Dataset) -> None:
        import psycopg

        self.setup_schema()
        with psycopg.connect(self.dsn) as conn:
            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO source_sites (url, sector, region, language, source_type)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (url) DO UPDATE SET
                        sector = EXCLUDED.sector,
                        region = EXCLUDED.region,
                        language = EXCLUDED.language,
                        source_type = EXCLUDED.source_type,
                        updated_at = now()
                    """,
                    [
                        (site.url, site.sector, site.region, site.language, site.source_type)
                        for site in dataset.source_sites
                    ],
                )
                cur.executemany(
                    """
                    INSERT INTO companies (
                        company_id, name, country, city, site_type,
                        certificate_keys, certificate_urls
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (company_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        country = EXCLUDED.country,
                        city = EXCLUDED.city,
                        site_type = EXCLUDED.site_type,
                        certificate_keys = EXCLUDED.certificate_keys,
                        certificate_urls = EXCLUDED.certificate_urls,
                        updated_at = now()
                    """,
                    [
                        (
                            company.company_id,
                            company.name,
                            company.country,
                            company.city,
                            company.site_type,
                            company.certificate_keys,
                            company.certificate_urls,
                        )
                        for company in dataset.companies
                    ],
                )
                cur.executemany(
                    """
                    INSERT INTO ingredients (ingredient_id, name, category, production_method)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (ingredient_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        category = EXCLUDED.category,
                        production_method = EXCLUDED.production_method,
                        updated_at = now()
                    """,
                    [
                        (
                            ingredient.ingredient_id,
                            ingredient.name,
                            ingredient.category.value,
                            ingredient.production_method,
                        )
                        for ingredient in dataset.ingredients
                    ],
                )
                cur.executemany(
                    """
                    INSERT INTO certification_relationships (
                        company_id,
                        ingredient_id,
                        primary_key,
                        secondary_key,
                        certificate_url,
                        evidence_source
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (company_id, ingredient_id, primary_key, secondary_key)
                    DO UPDATE SET
                        certificate_url = EXCLUDED.certificate_url,
                        evidence_source = EXCLUDED.evidence_source,
                        updated_at = now()
                    """,
                    [
                        (
                            relationship.company_id,
                            relationship.ingredient_id,
                            relationship.primary_key,
                            relationship.secondary_key,
                            relationship.certificate_url,
                            relationship.evidence_source,
                        )
                        for relationship in dataset.relationships
                    ],
                )
            conn.commit()

    def healthcheck(self) -> bool:
        import psycopg

        with psycopg.connect(self.dsn) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone()[0] == 1
