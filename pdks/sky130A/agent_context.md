# SkyWater SKY130A (130nm) — Agent Design Context

- **Nominal Supply:** `1.8 V` (`tt_025C_1v80`)
- **Default Stdcell Library & Site:** `sky130_fd_sc_hd`, site `unithd` (`0.46 µm × 2.72 µm`, double-height `unithddbl` `5.44 µm`), manufacturing grid `0.005 µm` (`dbu = 1000`).
- **Liberty / SDC Units:** `time_unit: 1ns`, `capacitive_load_unit: 1.0 pf`. Specify SDC periods/delays in `ns` and loads in `pf` (default clock period `10.0 ns`).
- **Metal Stack & Layer Roles:**
  - `li1` (local interconnect, `mcon` cut): used for standard-cell internals; do not use `li1` for global signal or PDN routing.
  - `met1` (H, pitch `0.34 µm`, min_w `0.14 µm`), `met2` (V, pitch `0.46 µm`, min_w `0.14 µm`), `met3` (H, pitch `0.68 µm`, min_w `0.30 µm`), `met4` (V, pitch `0.92 µm`, min_w `0.30 µm`), `met5` (H, pitch `3.40 µm`, min_w `1.60 µm`).
  - **IO Pins:** `pin_hor_layer: met3`, `pin_ver_layer: met2` (`pad_pin_hor_layer: met2`, `pad_pin_ver_layer: met3`).
  - **Signal Routing:** `met1`–`met5`.
  - **CTS / RC:** `clock_min_layer: met3`, `clock_max_layer: met5`, `rc_layer: met3`.
  - **PDN Mesh:** `met1` followpin rails (`0.48 µm`), `met4` vertical stripes/rings, `met5` horizontal stripes/rings.
- **Multi-Voltage / Power Switching:** Supported (`power_switches` and `level_shifters` available; `sky130_fd_io` padring supported). Use `tapvpwrvgnd` tapcells on switched domains.
- **Signoff Gates Supported:** STA/PAT, Antenna, GDS streamout, DRC, LVS, DFT, and GLS.
