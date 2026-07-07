from __future__ import annotations

import argparse
from pathlib import Path

from table_extractor import export_tables, extract_tables_from_pdf


def process_directory(input_dir: Path, output_dir: Path) -> list[dict]:
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_files = sorted(input_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {input_dir}")

    results = []
    for pdf_path in pdf_files:
        tables = extract_tables_from_pdf(str(pdf_path))
        result = export_tables(pdf_path.stem, tables, output_dir)
        results.append(result)
        print(f"Processed {pdf_path.name}: {len(tables)} table(s) exported")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract tables from PDF documents")
    parser.add_argument("--input", required=True, help="Folder containing PDF files")
    parser.add_argument("--output", required=True, help="Folder for generated JSON/CSV/Excel outputs")
    args = parser.parse_args()

    input_dir = Path(args.input).resolve()
    output_dir = Path(args.output).resolve()
    if not input_dir.exists():
        raise FileNotFoundError(f"Input folder does not exist: {input_dir}")

    results = process_directory(input_dir, output_dir)
    print(f"Completed. Generated {len(results)} document output(s).")


if __name__ == "__main__":
    main()
