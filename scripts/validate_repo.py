#!/usr/bin/env python3
"""Validate silis-pdk-configs: strict SSA schema, metal-stack cross-checks, index.json SHA-256s, and AST-lint fetch.py."""
import ast
import hashlib
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCHEMA_PATH = os.path.join(ROOT, "schemas", "pdk_config.v1.schema.json")
INDEX_PATH = os.path.join(ROOT, "index.json")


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


def validate_config_schema(cfg: dict, schema: dict, label: str):
    for k in schema["required"]:
        assert k in cfg, f"{label} missing required key '{k}'"

    ssa = cfg.get("ssa")
    assert isinstance(ssa, dict), f"{label}: ssa must be an object"
    ssa_sch = schema["properties"]["ssa"]
    for sk in ssa_sch["required"]:
        assert sk in ssa, f"{label}: ssa missing required key '{sk}'"

    # Sub-block required keys
    for blk in ("grid", "site_config", "interconnect", "power_pins", "pdn_defaults"):
        req = ssa_sch["properties"][blk]["required"]
        assert isinstance(ssa[blk], dict), f"{label}: ssa.{blk} must be an object"
        for rk in req:
            assert rk in ssa[blk], f"{label}: ssa.{blk} missing required key '{rk}'"

    # Optional capability blocks if present and non-null
    for opt_blk in ("padring", "power_switches", "level_shifters"):
        val = ssa.get(opt_blk)
        if val is not None:
            assert isinstance(val, dict), f"{label}: ssa.{opt_blk} must be an object or null"
            for rk in ssa_sch["properties"][opt_blk]["required"]:
                assert rk in val, f"{label}: ssa.{opt_blk} missing required key '{rk}'"

    # Metal-stack cross-field checks
    mstack = ssa.get("metal_stack") or []
    assert isinstance(mstack, list) and len(mstack) >= 2, f"{label}: ssa.metal_stack must have >= 2 layers"
    valid_layers = {str(m["name"]) for m in mstack if isinstance(m, dict) and m.get("name")}
    alias_layers = set((ssa.get("aliases") or {}).get("layers", {}).keys()) if isinstance(ssa.get("aliases"), dict) else set()
    allowed_layers = valid_layers | alias_layers

    ic = ssa["interconnect"]
    for lk in ("min_routing_layer", "max_routing_layer", "v_stripe_layer", "h_stripe_layer", "rail_layer"):
        assert ic[lk] in allowed_layers, f"{label}: ssa.interconnect.{lk}={ic[lk]!r} not in metal_stack {sorted(valid_layers)}"

    pdn = ssa["pdn_defaults"]
    for lk in ("rail_layer", "ring_v_layer", "ring_h_layer", "v_layer", "h_layer"):
        assert pdn[lk] in allowed_layers, f"{label}: ssa.pdn_defaults.{lk}={pdn[lk]!r} not in metal_stack {sorted(valid_layers)}"
    for fs in pdn.get("followpin_stripes") or []:
        assert fs.get("layer") in allowed_layers, f"{label}: followpin_stripes layer {fs.get('layer')!r} not in metal_stack"
    for pair in pdn.get("connect_pairs") or []:
        assert isinstance(pair, list) and len(pair) == 2, f"{label}: invalid connect_pairs entry {pair!r}"
        for lyr in pair:
            assert lyr in allowed_layers, f"{label}: connect_pairs layer {lyr!r} not in metal_stack"
    for pair in pdn.get("macro_connect_layers") or []:
        assert isinstance(pair, list) and len(pair) == 2, f"{label}: invalid macro_connect_layers entry {pair!r}"
        for lyr in pair:
            assert lyr in allowed_layers, f"{label}: macro_connect_layers layer {lyr!r} not in metal_stack"

    try:
        import jsonschema  # type: ignore
        jsonschema.validate(instance=cfg, schema=schema)
    except ImportError:
        pass


def main():
    schema = json.load(open(SCHEMA_PATH))
    index = json.load(open(INDEX_PATH))
    pdks = index.get("pdks", {})
    assert pdks, "index.json has no pdks"
    for pdk_id, meta in pdks.items():
        cfg_rel = meta["config"]
        cfg_path = os.path.join(ROOT, cfg_rel)
        assert os.path.isfile(cfg_path), f"Missing {cfg_path}"
        cfg = json.load(open(cfg_path))
        validate_config_schema(cfg, schema, cfg_rel)
        assert cfg["id"] == pdk_id, f"{cfg_rel} id mismatch: {cfg['id']} != {pdk_id}"
        assert sha256_file(cfg_path) == meta["config_sha256"], f"SHA-256 mismatch for {cfg_rel}"
        fetch_rel = meta.get("fetch")
        if fetch_rel:
            fetch_path = os.path.join(ROOT, fetch_rel)
            assert os.path.isfile(fetch_path), f"Missing {fetch_path}"
            ast_lint_fetch(fetch_path)
            assert sha256_file(fetch_path) == meta["fetch_sha256"], f"SHA-256 mismatch for {fetch_rel}"
        ctx_rel = meta.get("agent_context")
        if ctx_rel:
            ctx_path = os.path.join(ROOT, ctx_rel)
            assert os.path.isfile(ctx_path), f"Missing {ctx_path}"
            assert sha256_file(ctx_path) == meta["agent_context_sha256"], f"SHA-256 mismatch for {ctx_rel}"
    print(f"[PASS] Validated {len(pdks)} PDKs in {ROOT}")


if __name__ == "__main__":
    main()
