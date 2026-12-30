"""Field-level extraction accuracy on the synthetic sample set.

Regression harness for prompt/model changes. Synthetic data only — not a
real-world accuracy claim.
"""
import json
from pathlib import Path

from docauto.llm_client import FIELDS, MockLLMClient
from docauto.pipeline import process_directory

def main():
    here = Path(__file__).parent
    truth = json.loads((here / "sample_data" / "ground_truth.json").read_text())
    records = {r["source_file"]: r
               for r in process_directory(here / "sample_data", MockLLMClient())}
    total = correct = 0
    per_field = {f: [0, 0] for f in FIELDS}
    for fname, expected in truth.items():
        got = records.get(fname, {})
        for field in FIELDS:
            total += 1
            per_field[field][1] += 1
            if got.get(field) == expected[field]:
                correct += 1
                per_field[field][0] += 1
            else:
                print(f"MISMATCH {fname} {field}: got {got.get(field)!r}, "
                      f"expected {expected[field]!r}")
    print(f"Field accuracy: {correct}/{total} = {correct / total:.1%}")
    for field, (c, t) in per_field.items():
        print(f"  {field}: {c}/{t}")
    return 0 if correct == total else 1

if __name__ == "__main__":
    raise SystemExit(main())
