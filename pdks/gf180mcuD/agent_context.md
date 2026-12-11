# GlobalFoundries GF180MCU-D (180nm) — Agent Design Context

- **Nominal Supply:** `5.0 V` (`tt_025C_5v00`)
- **Default Stdcell Library & Site:** `gf180mcu_fd_sc_mcu9t5v0` (9-track, 5V), site `GF018hv5v_green_sc9` (`0.56 µm × 5.04 µm`), manufacturing grid `0.005 µm` (`dbu = 2000`).
- **Liberty / SDC Units:** `time_unit: 1ns`, `capacitive_load_unit: 1 pf`. Specify SDC periods/delays in `ns` and loads in `pf` (default clock period `10.0 ns`).
- **Metal Stack & Layer Roles (5LM_1TM_9K):**
  - `Metal1` (H, pitch `0.56 µm`, min_w `0.23 µm`), `Metal2` (V, pitch `0.56 µm`, min_w `0.28 µm`), `Metal3` (H, pitch `0.56 µm`, min_w `0.28 µm`), `Metal4` (V, pitch `0.56 µm`, min_w `0.28 µm`), `Metal5` (H, pitch `1.12 µm`, min_w `0.44 µm`).
  - **Signal Routing:** Use `Metal2` as `bottom_layer` for signal routing (`Metal2`–`Metal5`), reserving `Metal1` for cell internals, VDD/VSS followpins, and `Via1` pin access to avoid `M1.2a` (`< 0.23 µm`) spacing violations.
  - **IO Pins:** `pin_hor_layer: Metal3`, `pin_ver_layer: Metal2` (`pad_pin_hor_layer: Metal2`, `pad_pin_ver_layer: Metal3`).
  - **CTS / RC:** `clock_min_layer: Metal3`, `clock_max_layer: Metal5`, `rc_layer: Metal3`.
  - **PDN Mesh:** `Metal1` followpin rails (`0.60 µm`), `Metal4` vertical stripes/rings, `Metal5` horizontal stripes/rings.
- **Multi-Voltage / Power Switching:** Not supported (`power_switches: null`, `level_shifters: null`); `gf180mcu_fd_io` padring is supported.
- **Signoff Gates Supported:** STA/PAT, Antenna, GDS streamout, DRC, LVS, DFT, and GLS.
