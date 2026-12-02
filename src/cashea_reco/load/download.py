"""Download Dataset A (UCI Online Retail II) and verify it against a pinned sha256."""

import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
SHA256 = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
ZIP_NAME = "online_retail_ii.zip"
XLSX_NAME = "online_retail_II.xlsx"


class ChecksumError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_dataset(dest: Path, url: str = URL, sha256: str = SHA256) -> Path:
    """Return the verified zip in `dest`, downloading it only if missing or invalid."""
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / ZIP_NAME
    if target.exists() and _sha256(target) == sha256:
        return target
    part = dest / (ZIP_NAME + ".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, part.open("wb") as out:
            shutil.copyfileobj(resp, out)
        got = _sha256(part)
        if got != sha256:
            raise ChecksumError(f"sha256 mismatch for {url}: expected {sha256}, got {got}")
        part.replace(target)
    finally:
        part.unlink(missing_ok=True)
    return target


def extract_xlsx(zip_path: Path) -> Path:
    """Extract only the expected workbook (never arbitrary member paths)."""
    out = zip_path.parent / XLSX_NAME
    if out.exists():
        return out
    with zipfile.ZipFile(zip_path) as zf, zf.open(XLSX_NAME) as src, out.open("wb") as dst:
        shutil.copyfileobj(src, dst)
    return out
