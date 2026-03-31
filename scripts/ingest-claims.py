#!/usr/bin/env python3
"""
ingest-claims.py
Reads raw claims data from data/claims/raw-claims.json and validates basic structure.
Outputs a summary of ingestion results to stdout.
The full cleaning and validation is handled by the claims-cleaner agent.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

def main():
    raw_path = PROJECT_ROOT / "data" / "claims" / "raw-claims.json"

    if not raw_path.exists():
        print(f"ERROR: Raw claims file not found at {raw_path}", file=sys.stderr)
        print("Please place your claims data at data/claims/raw-claims.json")
        print("See data/claims/raw-claims-sample.json for the expected format.")
        sys.exit(1)

    with open(raw_path) as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            print(f"ERROR: Could not parse raw-claims.json: {e}", file=sys.stderr)
            sys.exit(1)

    claims = data if isinstance(data, list) else data.get("claims", [])
    total = len(claims)

    if total == 0:
        print("WARNING: No claims found in raw-claims.json", file=sys.stderr)
        sys.exit(1)

    # Basic field presence check
    required_fields = {"claim_id", "accident_date", "line_of_business", "paid_loss", "case_reserve"}
    missing_fields_count = 0
    lobs = set()
    for claim in claims:
        if isinstance(claim, dict):
            missing = required_fields - set(claim.keys())
            if missing:
                missing_fields_count += 1
            if "line_of_business" in claim:
                lobs.add(claim["line_of_business"])

    ingested_at = datetime.utcnow().isoformat() + "Z"

    print(f"[{ingested_at}] Claims ingestion summary:")
    print(f"  Total records:     {total}")
    print(f"  Missing fields:    {missing_fields_count} records")
    print(f"  Lines of business: {', '.join(sorted(lobs)) if lobs else 'unknown'}")
    print(f"  Source file:       {raw_path}")
    print(f"  Status:            Ready for claims-cleaner agent validation")

    # Write a simple ingestion log
    log_dir = PROJECT_ROOT / "data" / "claims"
    log_dir.mkdir(parents=True, exist_ok=True)
    log = {
        "ingested_at": ingested_at,
        "source_file": str(raw_path),
        "total_records": total,
        "records_with_missing_fields": missing_fields_count,
        "lines_of_business": sorted(lobs),
        "status": "ready_for_validation"
    }
    with open(log_dir / "ingestion-log.json", "w") as f:
        json.dump(log, f, indent=2)

    print(f"  Log written to:    data/claims/ingestion-log.json")
    sys.exit(0)

if __name__ == "__main__":
    main()
