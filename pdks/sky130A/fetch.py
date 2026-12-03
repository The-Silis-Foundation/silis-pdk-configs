"""Contracted PDK fetcher (stdlib + FetchHelpers only)."""
from pathlib import Path


def fetch(dest_dir: Path, version: dict, helpers) -> dict:
    method = version.get("method", "manual_local")
    if method == "volare":
        return helpers.run_volare(dest_dir, version)
    if method == "git_sparse":
        return helpers.run_git_sparse(dest_dir, version)
    if method == "archive":
        return helpers.download_and_extract(dest_dir, version)
    raise RuntimeError(f"Manual local PDK required for method={method}")
