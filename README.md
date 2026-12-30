# LLM Document Automation

A personal project that turns unstructured supplier-certificate-style documents into
validated, portal-ready structured data:

```
document (.txt/.md/.pdf/image)
  -> text extraction (plain text, PDF text layer, or OCR when available)
  -> LLM structured extraction (provider-agnostic, mock mode included)
  -> schema validation + business-rule checks
  -> CSV / JSON output ready for spreadsheet review or portal upload
```

It generalises a document-processing pattern from my production automation work
(OCR -> field extraction -> compliance-portal upload) into an open, testable
pipeline. All sample documents are synthetic; no real company data is included.

## Quick start (no API key needed)

```bash
python3 -m docauto.cli sample_data --out output/results.csv --json output/results.json
python3 evaluate.py
python3 -m unittest discover -s tests -v
```

Mock mode uses a deterministic rule-based extractor that mimics an LLM returning
structured JSON, so the whole pipeline and evaluation run offline.

## Using a real LLM

Any OpenAI-compatible chat-completions endpoint works:

```bash
export LLM_API_KEY=...            # your key
export LLM_BASE_URL=https://api.openai.com/v1   # or another provider
export LLM_MODEL=gpt-4o-mini      # or another model
python3 -m docauto.cli sample_data --provider openai-compatible --out output/results.csv
```

The prompt asks for strict JSON with the certificate schema; responses are parsed
defensively (code fences stripped) and then validated exactly like mock output.

## Optional OCR / PDF support

```bash
pip install -r requirements-optional.txt   # pypdf, pytesseract, Pillow
# OCR also needs the tesseract binary on your system
```

Without these, `.txt`/`.md` inputs still work and unsupported files are reported
as extraction errors rather than crashing the batch.

## Schema and validation

Extracted fields: `supplier_name`, `certificate_id`, `jurisdiction`,
`exemption_type`, `issue_date`, `expiry_date`, `verified`.
Validation checks required fields, ISO dates, expiry after issue, expiry not in
the past (flagged as `expired`, not dropped), and a recognised jurisdiction code.
Every record carries `status` (`ok` / `needs_review`) and `issues`, so a human
reviews only the exceptions — the same exception-first pattern used in
production document automation.

## Evaluation

`evaluate.py` runs the pipeline over the synthetic sample set and scores
field-level exact-match accuracy against `sample_data/ground_truth.json`.
This measures the mock extractor on synthetic data only; it is a regression
harness for prompt/model changes, not a claim about real-world accuracy.

## Layout

- `docauto/extract_text.py` — text/PDF/OCR extraction
- `docauto/llm_client.py` — mock + OpenAI-compatible clients, extraction prompt
- `docauto/validate.py` — schema and business-rule validation
- `docauto/pipeline.py` — batch orchestration, CSV/JSON writers
- `docauto/cli.py` — command-line entry point
- `sample_data/` — synthetic certificates + ground truth
- `tests/` — unit tests (stdlib `unittest`, no dependencies)
