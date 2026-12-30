"""CLI: python3 -m docauto.cli <input_dir> [--provider mock|openai-compatible]
       [--out results.csv] [--json results.json]"""
import argparse
import sys

from .llm_client import make_client
from .pipeline import process_directory, write_csv, write_json

def main(argv=None):
    parser = argparse.ArgumentParser(description="LLM document automation pipeline")
    parser.add_argument("input_dir", help="Directory of documents to process")
    parser.add_argument("--provider", default="mock",
                        choices=["mock", "openai-compatible"],
                        help="Extraction provider (default: mock, no API key needed)")
    parser.add_argument("--out", default="output/results.csv")
    parser.add_argument("--json", default=None)
    args = parser.parse_args(argv)

    records = process_directory(args.input_dir, make_client(args.provider))
    write_csv(records, args.out)
    if args.json:
        write_json(records, args.json)
    ok = sum(1 for r in records if r["status"] == "ok")
    print(f"Processed {len(records)} documents: {ok} ok, "
          f"{len(records) - ok} need review. Wrote {args.out}")
    for r in records:
        if r["status"] != "ok":
            print(f"  review {r['source_file']}: {';'.join(r['issues'])}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
