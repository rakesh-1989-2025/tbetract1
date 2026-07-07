# PDF Table Extractor

A Streamlit app and CLI tool for extracting tables-only content from PDF documents and exporting the results as JSON, CSV, and Excel.

## Features
- Upload a PDF in the Streamlit UI or process a folder from the command line.
- Extract tabular content only while ignoring narrative text.
- Export results as:
  - JSON per document
  - One CSV per table
  - One Excel workbook per document

## Setup
```bash
pip install -r requirements.txt
```

## Run the Streamlit app
```bash
streamlit run app.py
```

## Run the CLI
```bash
python main.py --input ./input --output ./output
```

## Assumptions
- The project works best for digital PDFs where the tables are clearly structured.
- For scanned PDFs, an OCR fallback is attempted when the required OCR dependencies are installed.
- Output files are written with a simple, deterministic naming pattern.

## Output format
Each document produces a JSON file named:
```text
<document_id>_tables.json
```

The JSON structure follows this format:
```json
{
  "document_id": "doc_001",
  "tables": [
    {
      "table_id": 1,
      "page_start": 2,
      "page_end": 2,
      "title": "",
      "columns": ["Date", "Description", "Amount"],
      "rows": [["2025-01-05", "Opening Balance", "5000.00"]]
    }
  ]
}
```
