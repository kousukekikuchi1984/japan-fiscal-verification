"""Reacquire exactly the catalogued bytes into a new directory."""
import gzip
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def contents(path):
    return gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()

def verify():
    for row in json.loads((ROOT / "sources/catalog.json").read_text()):
        path = ROOT / "sources" / row["file"]
        if hashlib.sha256(contents(path)).hexdigest() != row["sha256"]:
            raise ValueError(f"snapshot mismatch: {path}")

if __name__ == "__main__":
    verify()
    if len(sys.argv) == 2:
        target = Path(sys.argv[1])
        target.mkdir(exist_ok=False)
        for row in json.loads((ROOT / "sources/catalog.json").read_text()):
            with urllib.request.urlopen(row["url"], timeout=60) as response:
                raw = response.read()
            path = target / row["file"]
            path.write_bytes(gzip.compress(raw, mtime=0) if path.suffix == ".gz" else raw)
            print(path, hashlib.sha256(raw).hexdigest())
