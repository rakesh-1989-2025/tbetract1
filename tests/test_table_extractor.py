from pathlib import Path

from reportlab.pdfgen import canvas

from table_extractor import export_tables, extract_tables_from_pdf


def test_extract_and_export_tables(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    pdf_canvas = canvas.Canvas(str(pdf_path))
    pdf_canvas.drawString(100, 750, "Quarterly Report")
    pdf_canvas.drawString(100, 720, "Date")
    pdf_canvas.drawString(200, 720, "Amount")
    pdf_canvas.drawString(100, 700, "2025-01-01")
    pdf_canvas.drawString(200, 700, "100")
    pdf_canvas.save()

    tables = extract_tables_from_pdf(str(pdf_path))
    result = export_tables("sample", tables, tmp_path / "output")

    assert isinstance(tables, list)
    assert result["payload"]["document_id"] == "sample"
    assert Path(result["json_path"]).exists()
    assert Path(result["excel_path"]).exists()
    assert result["csv_paths"]
