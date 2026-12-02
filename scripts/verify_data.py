"""Verify the bundled raw-source and derived-CSV SHA-256 manifest."""
import hashlib
import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / "data/manifest.json").read_text(encoding="utf-8"))
with zipfile.ZipFile(root / "data/pmdata_p01_source.zip") as archive:
    for entry in manifest["files"]:
        actual = hashlib.sha256(archive.read(entry["file"])).hexdigest()
        if actual != entry["sha256"]:
            raise SystemExit(f"Checksum mismatch: {entry['file']}")
actual = hashlib.sha256((root / "data/pmdata_daily.csv").read_bytes()).hexdigest()
if actual != manifest["csv_sha256"]:
    raise SystemExit("Checksum mismatch: pmdata_daily.csv")
print(f"Verified 5 raw files and {manifest['daily_records']} daily records.")
