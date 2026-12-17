"""Download the FastAPI docs at a pinned tag and extract only the parts we need.

Usage: python scripts/download_corpus.py
Output: data/raw/{docs/en/docs/**, docs_src/**} and data/corpus_version.json
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import tarfile
from pathlib import PurePosixPath, Path

import httpx

TAG = "0.168.1"
URL = f"https://codeload.github.com/fastapi/fastapi/tar.gz/refs/tags/{TAG}"
KEEP_PREFIXES = ("docs/en/docs/", "docs_src/", "fastapi/openapi/docs.py")

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
VERSION_FILE = ROOT / "data" / "corpus_version.json"


def safe_relpath(member_name: str) -> PurePosixPath | None:
    """Strip the tarball's top folder; return None if the path is unsafe or unwanted."""
    parts = PurePosixPath(member_name).parts
    if len(parts) < 2:
        return None
    rel = PurePosixPath(*parts[1:])
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Unsafe path in tarball: {member_name}")
    if not str(rel).startswith(KEEP_PREFIXES):
        return None
    return rel


def main() -> None:
    print(f"Downloading {URL}")
    resp = httpx.get(URL, follow_redirects=True, timeout=120)
    resp.raise_for_status()
    data = resp.content
    sha256 = hashlib.sha256(data).hexdigest()
    print(f"{len(data) / 1e6:.1f} MB, sha256={sha256}")

    if RAW_DIR.exists():
        shutil.rmtree(RAW_DIR)
    RAW_DIR.mkdir(parents=True)

    n_files = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue  # skip dirs, symlinks, devices
            rel = safe_relpath(member.name)
            if rel is None:
                continue
            dest = RAW_DIR / Path(*rel.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            src = tar.extractfile(member)
            assert src is not None
            dest.write_bytes(src.read())
            n_files += 1

    if n_files == 0:
        raise SystemExit("No files extracted: check KEEP_PREFIXES against the repo layout.")

    VERSION_FILE.write_text(
        json.dumps({"repo": "fastapi/fastapi", "tag": TAG, "url": URL,
                    "sha256": sha256, "files_extracted": n_files}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Extracted {n_files} files to {RAW_DIR}")


if __name__ == "__main__":
    main()
