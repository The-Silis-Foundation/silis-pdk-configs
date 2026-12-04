"""Contracted PDK fetcher (stdlib + FetchHelpers only) for ORFS ASAP7."""
import fnmatch
import gzip
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ORFS_REPO = "https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git"
ORFS_COMMIT = "6326b8e7a5b6ca249524c9b56c78048abc9f9d30"


def _extract_brace_blocks(text: str, keyword: str) -> list[tuple[str, str]]:
    """Extract top-level `<keyword> (<name>) { ... }` blocks from Liberty text."""
    blocks: list[tuple[str, str]] = []
    pat = re.compile(rf"^\s*{keyword}\s*\(([^)]+)\)\s*\{{", re.MULTILINE)
    for m in pat.finditer(text):
        name = m.group(1).strip().strip('"')
        depth = 0
        end = m.start()
        for idx in range(m.start(), len(text)):
            ch = text[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = idx + 1
                    break
        if end > m.start():
            blocks.append((name, text[m.start():end]))
    return blocks


def _apply_dont_use(cell_text: str, patterns: list[str]) -> str:
    """Inject `dont_use : true;` into cells matching dont_use glob patterns."""
    if not patterns:
        return cell_text
    cell_hdr_re = re.compile(r"^([ \t]*cell\s*\(\s*\"?([^\s\)\"]+)\"?\s*\)\s*\{)", re.MULTILINE)
    def _repl(m: re.Match) -> str:
        hdr, cname = m.group(1), m.group(2)
        if any(fnmatch.fnmatch(cname, pat) for pat in patterns):
            return f"{hdr}\n  dont_use : true;"
        return hdr
    return cell_hdr_re.sub(_repl, cell_text)


def _merge_liberty_files(lib_files: list[Path], out_path: Path, dont_use_patterns: list[str] | None = None) -> None:
    """Merge multiple Liberty files into one, deduplicating templates before cells."""
    if not lib_files:
        raise RuntimeError("No Liberty files found to merge")
    base_text = lib_files[0].read_text(encoding="utf-8", errors="replace")
    cell_start_re = re.compile(r"^\s*cell\s*\(", re.MULTILINE)
    first_cell = cell_start_re.search(base_text)
    if not first_cell:
        raise RuntimeError(f"Malformed Liberty file (no cell block): {lib_files[0]}")

    header = base_text[:first_cell.start()]
    seen_templates: set[tuple[str, str]] = set()
    for kw in ("lu_table_template", "power_lut_template", "output_current_template"):
        for name, _ in _extract_brace_blocks(header, kw):
            seen_templates.add((kw, name))

    extra_templates: list[str] = []
    cell_blocks: list[str] = []

    base_end = base_text.rfind("}")
    if base_end > first_cell.start():
        cell_blocks.append(base_text[first_cell.start():base_end])

    for lf in lib_files[1:]:
        txt = lf.read_text(encoding="utf-8", errors="replace")
        for kw in ("lu_table_template", "power_lut_template", "output_current_template"):
            for name, blk in _extract_brace_blocks(txt, kw):
                if (kw, name) not in seen_templates:
                    seen_templates.add((kw, name))
                    extra_templates.append(blk)
        m = cell_start_re.search(txt)
        if not m:
            continue
        end_brace = txt.rfind("}")
        if end_brace == -1 or end_brace <= m.start():
            continue
        cell_blocks.append(txt[m.start():end_brace])

    merged = (
        header.rstrip()
        + "\n\n"
        + ("\n\n".join(extra_templates) + "\n\n" if extra_templates else "")
        + _apply_dont_use("\n\n".join(cell_blocks), dont_use_patterns or [])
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
                "flow/platforms/asap7/openRoad/make_tracks.tcl",
                "flow/platforms/asap7/setRC.tcl",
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
        src_tracks = tmp_path / "flow" / "platforms" / "asap7" / "openRoad" / "make_tracks.tcl"
        src_rc = tmp_path / "flow" / "platforms" / "asap7" / "setRC.tcl"

        if src_tracks.is_file():
            (dest_dir / "openRoad").mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_tracks, dest_dir / "openRoad" / "make_tracks.tcl")
        if src_rc.is_file():
            shutil.copy2(src_rc, dest_dir / "setRC.tcl")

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
    cfg_path = Path(__file__).parent / "config.json"
    dont_use: list[str] = []
    if cfg_path.is_file():
        dont_use = (json.loads(cfg_path.read_text()).get("ssa", {}).get("dont_use_cells") or [])
    _merge_liberty_files(tt_libs, merged_path, dont_use_patterns=dont_use)

    return {
        "status": "installed",
        "method": "git_sparse",
        "commit": commit,
        "lef_dir": str(lef_dst),
        "lib_dir": str(lib_dst),
        "merged_lib": str(merged_path),
    }
