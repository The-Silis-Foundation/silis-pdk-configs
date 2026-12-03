"""Contracted PDK fetcher (stdlib + FetchHelpers only) for ORFS ASAP7."""
import gzip
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ORFS_REPO = "https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git"
ORFS_COMMIT = "6326b8e7a5b6ca249524c9b56c78048abc9f9d30"


def _merge_liberty_files(lib_files: list[Path], out_path: Path) -> None:
    """Merge multiple Liberty files into one by appending cell(...) blocks."""
    if not lib_files:
        raise RuntimeError("No Liberty files found to merge")
    base_text = lib_files[0].read_text(encoding="utf-8", errors="replace")
    last_brace = base_text.rfind("}")
    if last_brace == -1:
        raise RuntimeError(f"Malformed Liberty file (no closing brace): {lib_files[0]}")

    extra_blocks: list[str] = []
    cell_start_re = re.compile(r"^\s*cell\s*\(", re.MULTILINE)
    for lf in lib_files[1:]:
        txt = lf.read_text(encoding="utf-8", errors="replace")
        m = cell_start_re.search(txt)
        if not m:
            continue
        end_brace = txt.rfind("}")
        if end_brace == -1 or end_brace <= m.start():
            continue
        extra_blocks.append(txt[m.start():end_brace])

    merged = (
        base_text[:last_brace].rstrip()
        + "\n\n"
        + "\n\n".join(extra_blocks)
        + "\n}\n"
    )
    out_path.write_text(merged, encoding="utf-8")


def fetch(dest_dir: Path, version: dict, helpers) -> dict:
    commit = version.get("commit", ORFS_COMMIT)
    if commit in ("", "asap7_local"):
        commit = ORFS_COMMIT
    repo = version.get("repo", ORFS_REPO)

    dest_dir.mkdir(parents=True, exist_ok=True)
    lef_dst = dest_dir / "lef"
    lib_dst = dest_dir / "lib"
    lef_dst.mkdir(parents=True, exist_ok=True)
    lib_dst.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="orfs_asap7_") as tmp:
        tmp_path = Path(tmp)
        subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
        subprocess.run(
            ["git", "remote", "add", "origin", repo],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "sparse-checkout", "init", "--cone"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "git",
                "sparse-checkout",
                "set",
                "flow/platforms/asap7/lef",
                "flow/platforms/asap7/lib/NLDM",
            ],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "fetch", "--depth", "1", "origin", commit],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "checkout", "FETCH_HEAD"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

        src_lef = tmp_path / "flow" / "platforms" / "asap7" / "lef"
        src_lib = tmp_path / "flow" / "platforms" / "asap7" / "lib" / "NLDM"

        for f in src_lef.iterdir():
            if f.is_file():
                shutil.copy2(f, lef_dst / f.name)

        for f in src_lib.iterdir():
            if f.is_file() and f.name.endswith(".lib.gz"):
                out_lib = lib_dst / f.name[:-3]
                with gzip.open(f, "rb") as gz_in, open(out_lib, "wb") as out_f:
                    shutil.copyfileobj(gz_in, out_f)
            elif f.is_file() and f.name.endswith(".lib"):
                shutil.copy2(f, lib_dst / f.name)

    tt_libs = sorted(lib_dst.glob("asap7sc7p5t_*_RVT_TT_*.lib"))
    tt_libs = [p for p in tt_libs if "merged" not in p.name]
    merged_path = lib_dst / "asap7sc7p5t_RVT_TT_merged.lib"
    _merge_liberty_files(tt_libs, merged_path)

    return {
        "status": "installed",
        "method": "git_sparse",
        "commit": commit,
        "lef_dir": str(lef_dst),
        "lib_dir": str(lib_dst),
        "merged_lib": str(merged_path),
    }
