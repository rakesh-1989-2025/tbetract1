from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import pdfplumber

try:
    import fitz  # PyMuPDF
except Exception:  # pragma: no cover - optional dependency
    fitz = None

try:
    from pdf2image import convert_from_path
except Exception:  # pragma: no cover - optional dependency
    convert_from_path = None

try:
    import pytesseract
except Exception:  # pragma: no cover - optional dependency
    pytesseract = None


def clean_cell(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_table(rows: List[List[Any]]) -> List[List[str]]:
    if not rows:
        return []

    max_cols = max(len(row) for row in rows)
    normalized: List[List[str]] = []
    for row in rows:
        padded = [clean_cell(cell) for cell in row] + [""] * (max_cols - len(row))
        normalized.append(padded)
    return normalized


def infer_columns_and_rows(table_rows: List[List[Any]]) -> Tuple[List[str], List[List[str]]]:
    cleaned_rows = normalize_table(table_rows)
    if not cleaned_rows:
        return ["Column 1"], []

    header = [cell if cell else f"Column {idx + 1}" for idx, cell in enumerate(cleaned_rows[0])]
    body_rows = cleaned_rows[1:]
    if len(body_rows) == 0:
        body_rows = []
    return header, body_rows


def should_merge_tables(prev: Dict[str, Any], current: Dict[str, Any]) -> bool:
    if not prev or not current:
        return False
    if prev.get("page_end", 0) + 1 != current.get("page_start", 0):
        return False
    prev_cols = prev.get("columns", [])
    curr_cols = current.get("columns", [])
    if len(prev_cols) != len(curr_cols):
        return False
    if not prev_cols or not curr_cols:
        return False
    common = sum(1 for a, b in zip(prev_cols, curr_cols) if a and b and a.lower() == b.lower())
    return common / max(1, len(prev_cols)) >= 0.5


def extract_tables_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    detected_tables: List[Dict[str, Any]] = []
    try:
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_tables = page.extract_tables(table_settings={
                    "vertical_strategy": "lines",
                    "horizontal_strategy": "lines",
                    "snap_tolerance": 3,
                    "join_tolerance": 3,
                }) or []
                for table_rows in page_tables:
                    columns, rows = infer_columns_and_rows(table_rows)
                    table_entry = {
                        "table_id": len(detected_tables) + 1,
                        "page_start": page_num,
                        "page_end": page_num,
                        "title": "",
                        "columns": columns,
                        "rows": rows,
                        "source": "pdfplumber",
                    }
                    if detected_tables and should_merge_tables(detected_tables[-1], table_entry):
                        last_table = detected_tables[-1]
                        last_table["rows"].extend(table_entry["rows"])
                        last_table["page_end"] = page_num
                    else:
                        detected_tables.append(table_entry)

                if not page_tables:
                    text = page.extract_text() or ""
                    if text:
                        lines = [line.strip() for line in text.splitlines() if line.strip()]
                        if len(lines) >= 2:
                            header_parts: List[str] | None = None
                            rows_candidate: List[List[str]] = []
                            for line in lines:
                                parts = [part.strip() for part in re.split(r"\s+", line) if part.strip()]
                                if len(parts) < 2:
                                    continue
                                if header_parts is None and not re.search(r"\d", line):
                                    header_parts = parts
                                elif re.search(r"\d", line):
                                    rows_candidate.append(parts)
                            if header_parts and rows_candidate:
                                detected_tables.append({
                                    "table_id": len(detected_tables) + 1,
                                    "page_start": page_num,
                                    "page_end": page_num,
                                    "title": "",
                                    "columns": header_parts,
                                    "rows": rows_candidate,
                                    "source": "text-fallback",
                                })
    except Exception as exc:  # pragma: no cover - runtime dependent
        detected_tables = []
        print(f"pdfplumber extraction failed: {exc}")

    if not detected_tables and convert_from_path and pytesseract:
        try:
            images = convert_from_path(str(pdf_path), dpi=300)
            for page_num, image in enumerate(images, start=1):
                text = pytesseract.image_to_string(image)
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                if len(lines) >= 2:
                    detected_tables.append({
                        "table_id": len(detected_tables) + 1,
                        "page_start": page_num,
                        "page_end": page_num,
                        "title": "OCR Extracted Table",
                        "columns": ["Text"],
                        "rows": [[line] for line in lines[:20]],
                        "source": "ocr",
                    })
        except Exception as exc:  # pragma: no cover - runtime dependent
            print(f"OCR fallback failed: {exc}")

    for index, table in enumerate(detected_tables, start=1):
        table["table_id"] = index
    return detected_tables


def export_tables(document_id: str, tables: List[Dict[str, Any]], output_dir: str | Path) -> Dict[str, Any]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    document_payload = {"document_id": document_id, "tables": []}
    csv_paths: List[Dict[str, str]] = []

    for table in tables:
        table_copy = dict(table)
        table_copy["rows"] = [list(row) for row in table.get("rows", [])]
        document_payload["tables"].append({
            "table_id": table_copy.get("table_id", 1),
            "page_start": table_copy.get("page_start", 1),
            "page_end": table_copy.get("page_end", 1),
            "title": table_copy.get("title", ""),
            "columns": table_copy.get("columns", []),
            "rows": table_copy.get("rows", []),
        })

        rows = table_copy.get("rows", [])
        columns = table_copy.get("columns", [])

        if rows:
            max_cols = max(len(r) for r in rows)

            if len(columns) < max_cols:
                columns.extend(
                    [f"Column_{i+1}" for i in range(len(columns), max_cols)]
                )

            columns = columns[:max_cols]

            rows = [
                r + [""] * (max_cols - len(r))
                if len(r) < max_cols
                else r[:max_cols]
                for r in rows
            ]

        df = pd.DataFrame(rows, columns=columns)
        csv_path = output_dir / f"{document_id}_table_{table_copy['table_id']}.csv"
        df.to_csv(csv_path, index=False)
        csv_paths.append({"table_id": table_copy["table_id"], "path": str(csv_path)})

    json_path = output_dir / f"{document_id}_tables.json"
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(document_payload, handle, indent=2)

    excel_path = output_dir / f"{document_id}_tables.xlsx"
    with pd.ExcelWriter(excel_path) as writer:
        if document_payload["tables"]:
            for table in document_payload["tables"]:
                df = pd.DataFrame(table.get("rows", []), columns=table.get("columns", []))
                sheet_name = f"Table {table['table_id']}"
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        else:
            pd.DataFrame([{"message": "No tables detected"}]).to_excel(writer, sheet_name="Summary", index=False)

    return {
        "document_id": document_id,
        "json_path": str(json_path),
        "excel_path": str(excel_path),
        "csv_paths": csv_paths,
        "payload": document_payload,
    }
