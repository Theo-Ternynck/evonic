from __future__ import annotations

import argparse
import csv
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
}


def _read_xml(zf: zipfile.ZipFile, name: str) -> ET.Element:
    return ET.fromstring(zf.read(name))


def _text_runs(node: ET.Element) -> list[str]:
    return [t.text or "" for t in node.findall(".//a:t", NS)]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _rels(zf: zipfile.ZipFile, name: str) -> dict[str, str]:
    root = _read_xml(zf, name)
    return {
        rel.attrib.get("Id", ""): rel.attrib.get("Target", "")
        for rel in root.findall("rel:Relationship", NS)
    }


def pptx_slides(path: Path) -> dict:
    with zipfile.ZipFile(path) as zf:
        pres_rels = _rels(zf, "ppt/_rels/presentation.xml.rels")
        pres = _read_xml(zf, "ppt/presentation.xml")
        slide_paths = []
        for slide_id in pres.findall(".//p:sldId", NS):
            rid = slide_id.attrib[f"{{{NS['r']}}}id"]
            target = pres_rels[rid]
            slide_paths.append("ppt/" + target.lstrip("/"))

        slides = []
        all_text = []
        media_refs = Counter()
        embedded_refs = Counter()

        for idx, slide_path in enumerate(slide_paths, start=1):
            root = _read_xml(zf, slide_path)
            rel_path = f"ppt/slides/_rels/{Path(slide_path).name}.rels"
            slide_rels = _rels(zf, rel_path) if rel_path in zf.namelist() else {}

            shapes = []
            for shape in root.findall(".//p:sp", NS):
                shape_name = ""
                cnv = shape.find(".//p:cNvPr", NS)
                if cnv is not None:
                    shape_name = cnv.attrib.get("name", "")
                text = _clean(" ".join(_text_runs(shape)))
                if text:
                    shapes.append({"shape": shape_name, "text": text})
                    all_text.append(text)

            tables = []
            for tbl in root.findall(".//a:tbl", NS):
                rows = []
                for tr in tbl.findall("a:tr", NS):
                    rows.append([_clean(" ".join(_text_runs(tc))) for tc in tr.findall("a:tc", NS)])
                if rows:
                    tables.append(rows)

            for rid, target in slide_rels.items():
                if target.startswith("../media/"):
                    media_refs[target.replace("../", "ppt/")] += 1
                if target.startswith("../embeddings/"):
                    embedded_refs[target.replace("../", "ppt/")] += 1

            notes_path = f"ppt/notesSlides/notesSlide{idx}.xml"
            notes = _clean(" ".join(_text_runs(_read_xml(zf, notes_path)))) if notes_path in zf.namelist() else ""

            slides.append(
                {
                    "slide": idx,
                    "path": slide_path,
                    "shapes": shapes,
                    "tables": tables,
                    "notes": notes,
                    "relationshipTargets": sorted(slide_rels.values()),
                }
            )

        media = []
        embeddings = []
        for info in zf.infolist():
            if info.filename.startswith("ppt/media/"):
                media.append({"name": info.filename, "bytes": info.file_size, "refs": media_refs[info.filename]})
            if info.filename.startswith("ppt/embeddings/"):
                embeddings.append({"name": info.filename, "bytes": info.file_size, "refs": embedded_refs[info.filename]})

        return {
            "path": str(path),
            "slideCount": len(slides),
            "slides": slides,
            "media": media,
            "embeddings": embeddings,
            "textWordCount": sum(len(t.split()) for t in all_text),
        }


def _shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = _read_xml(zf, "xl/sharedStrings.xml")
    strings = []
    for si in root.findall("x:si", NS):
        strings.append(_clean(" ".join(t.text or "" for t in si.findall(".//x:t", NS))))
    return strings


def _col_num(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)
    value = 0
    for char in letters:
        value = value * 26 + ord(char) - 64
    return value


def _cell_value(cell: ET.Element, shared: list[str]) -> str | int | float | None:
    cell_type = cell.attrib.get("t")
    value = cell.find("x:v", NS)
    inline = cell.find("x:is", NS)
    if cell_type == "s" and value is not None:
        return shared[int(value.text or 0)]
    if cell_type == "inlineStr" and inline is not None:
        return _clean(" ".join(t.text or "" for t in inline.findall(".//x:t", NS)))
    if value is None:
        return None
    raw = value.text or ""
    if cell_type == "str":
        return raw
    try:
        if "." in raw:
            return float(raw)
        return int(raw)
    except ValueError:
        return raw


def xlsx_workbook(path: Path, output_dir: Path) -> dict:
    with zipfile.ZipFile(path) as zf:
        shared = _shared_strings(zf)
        workbook = _read_xml(zf, "xl/workbook.xml")
        rels = _rels(zf, "xl/_rels/workbook.xml.rels")
        sheets = []

        for sheet in workbook.findall(".//x:sheet", NS):
            name = sheet.attrib["name"]
            rid = sheet.attrib[f"{{{NS['r']}}}id"]
            target = rels[rid].lstrip("/")
            sheet_path = f"xl/{target}" if not target.startswith("xl/") else target
            root = _read_xml(zf, sheet_path)
            rows = []
            max_cols = 0
            for row in root.findall(".//x:sheetData/x:row", NS):
                values = {}
                for cell in row.findall("x:c", NS):
                    ref = cell.attrib["r"]
                    values[_col_num(ref)] = _cell_value(cell, shared)
                if values:
                    max_col = max(values)
                    max_cols = max(max_cols, max_col)
                    rows.append([values.get(i) for i in range(1, max_col + 1)])

            csv_path = output_dir / f"{re.sub(r'[^A-Za-z0-9_-]+', '_', name).strip('_')}.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                writer.writerows(rows)

            non_empty = sum(1 for row in rows for item in row if item not in (None, ""))
            preview = rows[:8]
            sheets.append(
                {
                    "name": name,
                    "path": sheet_path,
                    "rows": len(rows),
                    "maxColumns": max_cols,
                    "nonEmptyCells": non_empty,
                    "csv": str(csv_path),
                    "preview": preview,
                }
            )

        tables = []
        for info in zf.infolist():
            if info.filename.startswith("xl/tables/") and info.filename.endswith(".xml"):
                root = _read_xml(zf, info.filename)
                columns = [col.attrib.get("name", "") for col in root.findall(".//x:tableColumn", NS)]
                tables.append(
                    {
                        "name": root.attrib.get("name", ""),
                        "displayName": root.attrib.get("displayName", ""),
                        "ref": root.attrib.get("ref", ""),
                        "columns": columns,
                    }
                )

        return {"path": str(path), "sheets": sheets, "tables": tables, "sharedStringCount": len(shared)}


def write_markdown(pptx: dict, xlsx: dict, path: Path) -> None:
    lines = [
        "# Source Extract",
        "",
        f"## PPTX: {Path(pptx['path']).name}",
        f"- Slides: {pptx['slideCount']}",
        f"- Extracted text words: {pptx['textWordCount']}",
        f"- Media files: {len(pptx['media'])}",
        f"- Embedded objects: {len(pptx['embeddings'])}",
        "",
        "### Slides",
    ]
    for slide in pptx["slides"]:
        lines.append(f"#### Slide {slide['slide']}")
        text_items = [shape["text"] for shape in slide["shapes"]]
        if text_items:
            for item in text_items:
                lines.append(f"- {item}")
        else:
            lines.append("- No extractable text.")
        if slide["tables"]:
            lines.append("- Tables:")
            for table in slide["tables"]:
                for row in table[:12]:
                    lines.append(f"  - {' | '.join(str(cell) for cell in row)}")
        if slide["notes"]:
            lines.append(f"- Notes: {slide['notes']}")
        lines.append("")

    lines.extend(
        [
            f"## XLSX: {Path(xlsx['path']).name}",
            f"- Shared strings: {xlsx['sharedStringCount']}",
            "",
            "### Tables",
        ]
    )
    for table in xlsx["tables"]:
        lines.append(f"- {table['displayName']} ({table['ref']}): {', '.join(table['columns'])}")
    lines.append("")
    lines.append("### Sheets")
    for sheet in xlsx["sheets"]:
        lines.append(
            f"#### {sheet['name']} ({sheet['rows']} rows x {sheet['maxColumns']} columns, "
            f"{sheet['nonEmptyCells']} non-empty cells)"
        )
        for row in sheet["preview"]:
            lines.append(f"- {' | '.join('' if v is None else str(v) for v in row)}")
        lines.append(f"- CSV extract: {sheet['csv']}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pptx", required=True, type=Path)
    parser.add_argument("--xlsx", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    pptx = pptx_slides(args.pptx)
    xlsx = xlsx_workbook(args.xlsx, args.out)
    bundle = {"pptx": pptx, "xlsx": xlsx}

    (args.out / "source_extract.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    write_markdown(pptx, xlsx, args.out / "source_extract.md")


if __name__ == "__main__":
    main()
