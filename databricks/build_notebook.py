"""
Helper script to convert supply_chain_databricks_etl_ml.py into an importable .ipynb notebook.
"""
import os
import nbformat as nbf

BASE_DIR = os.path.dirname(__file__)
PY_PATH = os.path.join(BASE_DIR, "supply_chain_databricks_etl_ml.py")
IPYNB_PATH = os.path.join(BASE_DIR, "supply_chain_databricks_etl_ml.ipynb")


def convert_to_ipynb():
    with open(PY_PATH, "r", encoding="utf-8") as f:
        text = f.read()

    # Split by Databricks "# COMMAND ----------" separator
    raw_cells = text.replace("# Databricks notebook source\n", "").split("# COMMAND ----------")
    nb = nbf.v4.new_notebook()
    cells = []

    for block in raw_cells:
        lines = [line for line in block.strip("\n").splitlines()]
        if not lines:
            continue
        if all(line.startswith("# MAGIC") for line in lines if line.strip()):
            md_lines = []
            for line in lines:
                cleaned = line.replace("# MAGIC %md", "").replace("# MAGIC ", "").replace("# MAGIC", "")
                md_lines.append(cleaned)
            md_text = "\n".join(md_lines).strip()
            if md_text:
                cells.append(nbf.v4.new_markdown_cell(md_text))
        else:
            # Handle mixed magic header + code if any
            md_part = []
            code_part = []
            for line in lines:
                if line.startswith("# MAGIC"):
                    md_part.append(line.replace("# MAGIC %md", "").replace("# MAGIC ", "").replace("# MAGIC", ""))
                else:
                    code_part.append(line)
            if md_part and "\n".join(md_part).strip():
                cells.append(nbf.v4.new_markdown_cell("\n".join(md_part).strip()))
            if code_part and "\n".join(code_part).strip():
                cells.append(nbf.v4.new_code_cell("\n".join(code_part).strip()))

    nb["cells"] = cells
    with open(IPYNB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Created importable Databricks notebook: {IPYNB_PATH}")


if __name__ == "__main__":
    convert_to_ipynb()
