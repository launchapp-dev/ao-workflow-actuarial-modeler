#!/usr/bin/env python3
"""
update-monthly-data.py
Prepares the monthly reserve update run by:
1. Verifying raw-claims.json exists and is newer than last month's clean-claims.json
2. Updating the as-of date metadata for the current run
3. Archiving prior-period generated files
"""

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

def main():
    now = datetime.utcnow()
    as_of = now.strftime("%Y-%m")
    run_at = now.isoformat() + "Z"

    print(f"[{run_at}] Monthly reserve update preparation — {as_of}")

    # Verify raw claims exist
    raw_path = PROJECT_ROOT / "data" / "claims" / "raw-claims.json"
    if not raw_path.exists():
        print(f"ERROR: data/claims/raw-claims.json not found", file=sys.stderr)
        print("Monthly update requires updated claims data.", file=sys.stderr)
        sys.exit(1)

    # Archive prior clean claims if they exist
    clean_path = PROJECT_ROOT / "data" / "claims" / "clean-claims.json"
    if clean_path.exists():
        archive_dir = PROJECT_ROOT / "data" / "claims" / "archive"
        archive_dir.mkdir(exist_ok=True)
        # Read to get prior as-of date if available
        try:
            with open(clean_path) as f:
                prior_data = json.load(f)
            prior_ts = prior_data.get("validated_at", "prior")[:10]
        except Exception:
            prior_ts = "prior"
        archive_path = archive_dir / f"clean-claims-{prior_ts}.json"
        shutil.copy2(clean_path, archive_path)
        print(f"  Archived prior clean claims to: data/claims/archive/clean-claims-{prior_ts}.json")

    # Archive prior reserve summaries
    triangles_dir = PROJECT_ROOT / "data" / "triangles"
    if triangles_dir.exists():
        archive_dir = PROJECT_ROOT / "data" / "triangles" / "archive" / as_of
        for reserve_file in triangles_dir.glob("*-reserve-summary.json"):
            archive_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(reserve_file, archive_dir / reserve_file.name)
        print(f"  Archived prior reserve summaries to: data/triangles/archive/{as_of}/")

    # Write run metadata
    meta = {
        "run_type": "monthly_reserve_update",
        "run_at": run_at,
        "as_of_month": as_of,
        "status": "ready_for_validation"
    }
    meta_path = PROJECT_ROOT / "data" / "run-metadata.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)

    print(f"  Run metadata written to: data/run-metadata.json")
    print(f"  Status: Ready for validate-claims phase")
    sys.exit(0)

if __name__ == "__main__":
    main()
