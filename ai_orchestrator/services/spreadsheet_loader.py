import csv
from pathlib import Path

from ai_orchestrator.domain import FamiqsCertificationRow, SourceSite
from ai_orchestrator.services.normalization import clean_text


class SpreadsheetSourceLoader:
    def load_news_sites(self, path: Path, sheet_name: str = "News sites") -> list[SourceSite]:
        if path.suffix.lower() == ".xlsx":
            rows = self._read_xlsx_sheet(path, sheet_name)
        else:
            rows = self._read_csv(path)
        return [self._source_site(row) for row in rows if clean_text(row.get("Websites to crawl"))]

    def load_famiqs_rows(
        self,
        path: Path,
        sheet_name: str = "FAMIQS-Export",
    ) -> list[FamiqsCertificationRow]:
        if path.suffix.lower() == ".xlsx":
            rows = self._read_xlsx_sheet(path, sheet_name)
        else:
            rows = self._read_csv(path)
        return [self._famiqs_row(row) for row in rows if clean_text(row.get("Site-Name"))]

    def _read_csv(self, path: Path) -> list[dict[str, str]]:
        with path.open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    def _read_xlsx_sheet(self, path: Path, sheet_name: str) -> list[dict[str, str]]:
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            sheet = workbook[sheet_name]
            rows = sheet.iter_rows(values_only=True)
            headers = [str(cell).strip() if cell is not None else "" for cell in next(rows)]
            result = []
            for row in rows:
                record = {
                    headers[index]: "" if value is None else str(value)
                    for index, value in enumerate(row)
                    if index < len(headers) and headers[index]
                }
                if any(clean_text(value) for value in record.values()):
                    result.append(record)
            return result
        finally:
            workbook.close()

    def _source_site(self, row: dict[str, str]) -> SourceSite:
        return SourceSite(
            url=clean_text(row.get("Websites to crawl")) or "",
            sector=clean_text(row.get("Sector")),
            region=clean_text(row.get("Region")),
            language=clean_text(row.get("Language")),
        )

    def _famiqs_row(self, row: dict[str, str]) -> FamiqsCertificationRow:
        return FamiqsCertificationRow(
            primary_key=clean_text(row.get("Primary-Key")) or "",
            secondary_key=clean_text(row.get("Secondary-Key")) or "",
            ingredient_name=clean_text(row.get("Ingredients")) or "NO INGREDIENTS",
            site_name=clean_text(row.get("Site-Name")) or "UNKNOWN COMPANY",
            site_type=clean_text(row.get("Type")),
            country=clean_text(row.get("Country")),
            city=clean_text(row.get("City")),
            certificate_url=clean_text(row.get("FAMIQS-Website")),
        )
