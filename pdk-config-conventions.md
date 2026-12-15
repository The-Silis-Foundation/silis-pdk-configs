# Silis PDK Config Conventions (`silis-pdk-configs`)

Developer guide for modifying existing PDK manifests and adding new PDKs to **Silis** without hardcoding PDK-specific `if/elif` branches in Python.

---

## 1. Repository Layout

```text
silis-pdk-configs/
├── index.json                      # Master catalog + SHA-256 integrity hashes
├── schemas/pdk_config.v1.schema.json
├── scripts/validate_repo.py        # Schema, metal-stack, SHA-256, and AST safety checks
└── pdks/<pdk_id>/
    ├── config.json                 # Declarative SSA manifest (paths, corners, ssa, verify)
    ├── fetch.py                    # Contracted stdlib-only fetcher (optional for manual_local)
    └── agent_context.md            # Concise agent/LLM design rules (units, stack, layers, signoff)
```

---

## 2. Core Architectural Rules

1. **Zero Hardcoded PDKs in `silis` Python:** All PDK geometry, DBU, sites, metal layers, cells, corners, LEF/GDS paths, and design guidance live here—never in `silis/` Python `if/elif` ladders.
2. **Exact Schema Compliance:** Every `pdks/<id>/config.json` must validate against `schemas/pdk_config.v1.schema.json`.
3. **Safe, Stdlib-Only Fetchers (`fetch.py`):**
   - Must expose `def fetch(dest_dir: Path, version: dict, helpers) -> dict`.
   - Use only Python stdlib + the passed `helpers` (`FetchHelpers`: `run_volare`, `run_git_sparse`, `download_and_extract`).
   - `scripts/validate_repo.py` AST-lints every `fetch.py` and **bans** `eval()`, `exec()`, `os.system()`, and `subprocess(..., shell=True)`.
4. **SHA-256 Integrity in `index.json`:** Every change to `config.json`, `fetch.py`, or `agent_context.md` **must** update its `*_sha256` in `index.json`.

---

## 3. Modifying an Existing PDK

1. Edit `pdks/<pdk_id>/config.json`, `fetch.py`, or `agent_context.md`:
   - Keep `paths.tech_lef`, `paths.std_cell_lef`, `paths.extra_lefs` (auxiliary IO/HVL/power-switch LEFs loaded in every OpenROAD run), and `paths.macro_lefs` (SRAM/hard macros shown in Macro IP Catalog) using `${PDK_ROOT}/...` placeholders.
   - Keep `corners.<corner>.lib` + `default_corner` accurate (`SSAForge.get_pdk_paths()` resolves `liberty` and `corners` from top-level `corners`).
   - Keep `ssa.interconnect` layer names consistent with `ssa.metal_stack` (or `ssa.aliases.layers`).
   - Keep `agent_context.md` focused on grounded design facts (units, site/row height, metal stack, IO/CTS/PDN layers, `dont_use_cells`, UPF & signoff support)—never internal engine debugging notes.
2. Recompute SHA-256 hashes in `index.json`:
   ```bash
   python3 -c '
   import hashlib, json, pathlib
   root = pathlib.Path(".")
   idx = json.loads((root / "index.json").read_text())
   for pid, entry in idx["pdks"].items():
       for k in ("config", "fetch", "agent_context"):
           if k in entry:
               entry[f"{k}_sha256"] = hashlib.sha256((root / entry[k]).read_bytes()).hexdigest()
   (root / "index.json").write_text(json.dumps(idx, indent=2) + "\n")
   '
   ```
3. Validate before committing:
   ```bash
   python3 scripts/validate_repo.py
   ```

---

## 4. Adding a New PDK

1. **Create `pdks/<new_pdk_id>/config.json`** (`schema_version: 1`):
   - Top-level metadata: `id`, `family`, `aliases`, `display_name`, `node_nm`, `license`, `nominal_voltage`, `default_clock_period_ns`, `default_version`, `versions`, `tool_support`, `paths`, `corners`, `default_corner`, `macrocache`.
   - `ssa` block (all required by `pdk_config.v1.schema.json`):
     - `grid`: `dbu_per_micron`, `manufacturing_grid_um`
     - `site_config`: `site_name`, `width`, `height` (plus optional `double_site_name`, `double_height`)
     - `metal_stack`: ordered list of `{ "name": ..., "direction": "HORIZONTAL"|"VERTICAL" }`
     - `interconnect`: `min_routing_layer`, `max_routing_layer`, `v_stripe_layer`, `h_stripe_layer`, `rail_layer`, `rail_width`
     - `power_pins`, `pdn_defaults`, `cells` (`tapcells`, `endcaps`, `tie_hi`/`tie_lo`, `fillers`, `decap`, `clock_tree`, `dont_use_cells`)
     - Optional capability blocks: `padring`, `power_switches`, `level_shifters`
   - `verify`: `required_files` (using `${PDK_ROOT}/...`) for `silis -pdk verify <new_pdk_id>`.
2. **Create `pdks/<new_pdk_id>/fetch.py`** (unless `method: "manual_local"`):
   - Pin upstream `archives` with explicit `url` + `sha256` in `versions.<ver>` whenever possible (preferred for reproducible clean-room installs), or use `volare` / `git_sparse`.
3. **Create `pdks/<new_pdk_id>/agent_context.md`**:
   - Verify every layer name, pitch, min width, site height, and Liberty unit directly against the actual PDK LEF/Liberty files.
4. **Register in `index.json`**, update SHA-256s, and run:
   ```bash
   python3 scripts/validate_repo.py
   ```
5. **Test end-to-end with Silis** in an isolated `SILIS_HOME`:
   ```bash
   SILIS_PDK_CONFIG_REPO="$(pwd)" SILIS_HOME=/tmp/test_pdk_home silis -pdk sync
   SILIS_PDK_CONFIG_REPO="$(pwd)" SILIS_HOME=/tmp/test_pdk_home silis -pdk install <new_pdk_id>
   SILIS_HOME=/tmp/test_pdk_home silis -pdk verify <new_pdk_id>
   ```
