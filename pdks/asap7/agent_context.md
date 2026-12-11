# ASAP7 Predictive FinFET (7nm) — Agent Design Context

- **Nominal Supply:** `0.7 V` (`tt_025C_0v70`)
- **Default Stdcell Library & Site:** `asap7sc7p5t` (`asap7sc7p5t_28_R_1x_220121a.lef`), site `asap7sc7p5t` (`0.054 µm × 0.27 µm`), `dbu = 1000`.
- **Die Sizing Note:** `0.27 µm` row height is ~10x smaller than Sky130 — size small blocks around `10–25 µm`, not `120 µm`.
- **Liberty / SDC Units:** `time_unit: 1ps`, `capacitive_load_unit: 1 ff`. ASAP7 Liberty uses **picoseconds (`ps`)** and **femtofarads (`ff`)**, not `ns`/`pf` (default clock period `1000.0 ps` = `1.0 ns`).
- **Metal Stack & Layer Roles (verified from `asap7_tech_1x_201209.lef`):**
  - `M1` (V, pitch `0.036 µm`, min_w `0.018 µm`), `M2` (H, pitch `0.045 µm`, min_w `0.018 µm`), `M3` (V, pitch `0.036 µm`, min_w `0.018 µm`), `M4` (H, pitch `0.048 µm`, min_w `0.024 µm`), `M5` (V, pitch `0.048 µm`, min_w `0.024 µm`), `M6` (H, pitch `0.064 µm`, min_w `0.032 µm`), `M7` (V, pitch `0.064 µm`, min_w `0.032 µm`), `M8` (H, pitch `0.080 µm`, min_w `0.040 µm`), `M9` (V, pitch `0.080 µm`, min_w `0.040 µm`).
  - **IO Pins:** `pin_hor_layer: M4`, `pin_ver_layer: M5` (`pad_pin_hor_layer: M4`, `pad_pin_ver_layer: M5`).
  - **Signal & CTS Routing:** `M2`–`M7` (`rc_layer: M3`).
  - **PDN Mesh:** `M1` + `M2` followpins (`0.018 µm`), `M5` vertical / `M6` horizontal stripes and rings.
- **Dont-Use Cells:** `*x1p*_ASAP7*`, `*xp*_ASAP7*`, `SDF*`, `ICG*`.
- **Signoff Gates Supported:** STA/PAT and Antenna are supported; Magic GDS/DRC and Netgen LVS are not available for this predictive PDK.
