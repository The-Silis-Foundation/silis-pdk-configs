"""Contracted PDK fetcher (stdlib + FetchHelpers only)."""
import os
from pathlib import Path


def _expose_flat_symlinks(dest_dir: Path) -> None:
    libs_ref = dest_dir / "libs.ref"
    if not libs_ref.is_dir():
        return
    mappings = [
        ("gf180mcu_5LM_1TM_9K_9t_tech.lef", [
            "gf180mcu_fd_sc_mcu9t5v0/techlef/gf180mcu_fd_sc_mcu9t5v0__nom.tlef",
            "gf180mcu_fd_sc_mcu9t5v0/techlef/*.tlef",
        ]),
        ("gf180mcu_5LM_1TM_9K_9t_sc.lef", [
            "gf180mcu_fd_sc_mcu9t5v0/lef/gf180mcu_fd_sc_mcu9t5v0.lef",
            "gf180mcu_fd_sc_mcu9t5v0/lef/*.lef",
        ]),
        ("gf180mcu_fd_io.lef", [
            "gf180mcu_fd_io/lef/gf180mcu_fd_io.lef",
            "gf180mcu_fd_io/lef/*.lef",
        ]),
        ("gf180mcu_fd_sc_mcu9t5v0__tt_025C_5v00.lib", [
            "gf180mcu_fd_sc_mcu9t5v0/lib/gf180mcu_fd_sc_mcu9t5v0__tt_025C_5v00.lib",
            "gf180mcu_fd_sc_mcu9t5v0/lib/*tt_025C_5v00*.lib",
        ]),
    ]
    for flat_name, patterns in mappings:
        dst = dest_dir / flat_name
        if dst.exists() or dst.is_symlink():
            continue
        target = None
        for pat in patterns:
            hits = sorted(libs_ref.glob(pat))
            if hits:
                target = hits[0]
                break
        if target and target.is_file():
            os.symlink(os.path.relpath(target, dest_dir), dst)


def fetch(dest_dir: Path, version: dict, helpers) -> dict:
    method = version.get("method", "manual_local")
    if method == "volare":
        res = helpers.run_volare(dest_dir, version)
        _expose_flat_symlinks(Path(dest_dir))
        return res
    if method == "git_sparse":
        return helpers.run_git_sparse(dest_dir, version)
    if method == "archive":
        return helpers.download_and_extract(dest_dir, version)
    raise RuntimeError(f"Manual local PDK required for method={method}")
