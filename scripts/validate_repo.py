#!/usr/bin/env python3
"""Validate silis-pdk-configs: schema, index.json SHA-256s, and AST-lint fetch.py."""
import ast
import hashlib
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCHEMA_PATH = os.path.join(ROOT, "schemas", "pdk_config.v1.schema.json")
INDEX_PATH = os.path.join(ROOT, "index.json")

REQUIRED_KEYS = json.load(open(SCHEMA_PATH))["required"]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ast_lint_fetch(path: str):
    tree = ast.parse(open(path).read(), filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                raise ValueError(f"{path}: banned call {node.func.id}()")
            if isinstance(node.func, ast.Attribute) and node.func.attr == "system":
                raise ValueError(f"{path}: banned os.system()")
            if isinstance(node.func, ast.Attribute) and node.func.attr in ("run", "Popen", "call"):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        raise ValueError(f"{path}: banned subprocess(..., shell=True)")


def main():
    index = json.load(open(INDEX_PATH))
    pdks = index.get("pdks", {})
    assert pdks, "index.json has no pdks"
    for pdk_id, meta in pdks.items():
        cfg_rel = meta["config"]
        cfg_path = os.path.join(ROOT, cfg_rel)
        assert os.path.isfile(cfg_path), f"Missing {cfg_path}"
        cfg = json.load(open(cfg_path))
        for k in REQUIRED_KEYS:
            assert k in cfg, f"{cfg_rel} missing required key '{k}'"
        assert cfg["id"] == pdk_id, f"{cfg_rel} id mismatch: {cfg['id']} != {pdk_id}"
        assert sha256_file(cfg_path) == meta["config_sha256"], f"SHA-256 mismatch for {cfg_rel}"
        fetch_rel = meta.get("fetch")
        if fetch_rel:
            fetch_path = os.path.join(ROOT, fetch_rel)
            assert os.path.isfile(fetch_path), f"Missing {fetch_path}"
            ast_lint_fetch(fetch_path)
            assert sha256_file(fetch_path) == meta["fetch_sha256"], f"SHA-256 mismatch for {fetch_rel}"
    print(f"[PASS] Validated {len(pdks)} PDKs in {ROOT}")


if __name__ == "__main__":
    main()
