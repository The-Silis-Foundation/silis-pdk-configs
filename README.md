# silis-pdk-configs

Canonical v1 declarative PDK manifests and verified fetchers for **Silis**.

- `schemas/pdk_config.v1.schema.json`: Strict JSON Schema for `pdks/<id>/config.json`.
- `index.json`: Fast catalog with SHA-256 checksums for `silis pdk list --remote` and `silis pdk sync`.
- `scripts/validate_repo.py`: Schema, SHA-256, and AST safety validator.
