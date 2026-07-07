from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st
import pandas as pd

from table_extractor import export_tables, extract_tables_from_pdf

st.set_page_config(page_title="PDF Table Extractor", page_icon="📄", layout="wide")

st.title("PDF Table Extractor")
st.write("Upload a PDF and extract only the tabular content into JSON, CSV, and Excel outputs.")

uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])

if uploaded_file is not None:
    if st.button("Extract tables"):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir) / uploaded_file.name
            temp_path.write_bytes(uploaded_file.getvalue())

            with st.spinner("Extracting tables..."):
                tables = extract_tables_from_pdf(str(temp_path))
                result = export_tables(temp_path.stem, tables, Path(temp_dir) / "output")

            st.success(f"Found {len(tables)} table(s).")
            st.subheader("JSON preview")
            st.json(result["payload"])

            if tables:
                st.subheader("Extracted tables")
                for table in tables:
                    st.markdown(f"### Table {table['table_id']} (pages {table['page_start']}-{table['page_end']})")
                    df = pd.DataFrame(table.get("rows", []), columns=table.get("columns", []))
                    st.dataframe(df, use_container_width=True)
            else:
                st.info("No tables were detected. The output files will still be created.")

            st.subheader("Downloads")
            with open(result["json_path"], "rb") as handle:
                st.download_button("Download JSON", handle.read(), file_name=f"{temp_path.stem}_tables.json", mime="application/json")

            with open(result["excel_path"], "rb") as handle:
                st.download_button("Download Excel", handle.read(), file_name=f"{temp_path.stem}_tables.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

            for csv_entry in result.get("csv_paths", []):
                with open(csv_entry["path"], "rb") as handle:
                    st.download_button(
                        f"Download CSV Table {csv_entry['table_id']}",
                        handle.read(),
                        file_name=Path(csv_entry["path"]).name,
                        mime="text/csv",
                    )
