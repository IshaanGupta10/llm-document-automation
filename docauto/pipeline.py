"""Batch pipeline: extract text -> LLM extraction -> validate -> write output."""
import csv
import json
from pathlib import Path

from .extract_text import ExtractionError, extract_text
from .llm_client import FIELDS, LLMError
from .validate import validate_record

SUPPORTED = {".txt", ".md", ".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"}

def process_file(path, client):
    record = {"source_file": Path(path).name}
    try:
        text = extract_text(path)
        extracted = client.extract(text)
    except (ExtractionError, LLMError) as e:
        record.update({field: None for field in FIELDS})
        record.update(status="needs_review", issues=[f"extraction_error:{e}"])
        return record
    record.update(extracted)
    status, issues = validate_record(extracted)
    record.update(status=status, issues=issues)
    return record

def process_directory(directory, client):
    files = sorted(p for p in Path(directory).iterdir()
                   if p.is_file() and p.suffix.lower() in SUPPORTED)
    return [process_file(p, client) for p in files]

def write_csv(records, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    columns = ["source_file"] + FIELDS + ["status", "issues"]
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for record in records:
            row = {c: record.get(c) for c in columns}
            row["issues"] = ";".join(record.get("issues", []))
            writer.writerow(row)

def write_json(records, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
