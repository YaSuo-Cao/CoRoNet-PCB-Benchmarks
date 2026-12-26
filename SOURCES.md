# Benchmark Provenance, Attribution, and Licensing

This benchmark suite curates **34 real-world multi-layer PCB designs** (21 two-layer, 8 four-layer, and 5 six-layer) drawn from public EDA benchmarks and open-source hardware repositories. All boards were uniformly preprocessed with KiCad 9.0.1 (`scripts/kicad_prep.py`) by stripping existing copper tracks, vias, and copper pours, and removing power/ground and single-pad nets so that every router is evaluated on identical signal-net routing tasks.

## Licensing & Takedown Notice

- **Repository scripts, metadata, and documentation** (`scripts/`, `manifest.json`, `README.md`, `SOURCES.md`) are released under the **MIT License** (see [`LICENSE`](LICENSE)).
- **Individual PCB benchmark files** (`boards/`) are preprocessed, copper-stripped geometric routing inputs derived from the upstream open-source projects listed below. Each board remains subject to its **original upstream license and copyright holder**. Where available, verbatim upstream license texts are preserved in [`LICENSES/`](LICENSES/).
- **Academic Use & Removal Policy**: These preprocessed files are redistributed solely for non-commercial academic benchmarking and reproducible EDA research. If you are a copyright holder of any upstream design and wish to update attribution or have your design removed from this repository, please open an issue or contact the maintainer (`caojianhao@nudt.edu.cn`), and it will be addressed promptly.

## Complete 34-Board Provenance Table

| # | Board ID | Layers | Group | Signal Nets | Pads | Connections | Upstream Source | Commit | License |
|---:|:---|:---:|:---|---:|---:|---:|:---|:---|:---|
| 1 | `01_2L_bm1` | 2L | `legacy_2L` | 93 | 208 | 115 | [KiCad-Benchmark/bm1](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 2 | `02_2L_bm2` | 2L | `legacy_2L` | 13 | 32 | 19 | [KiCad-Benchmark/bm2](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 3 | `03_2L_bm6` | 2L | `legacy_2L` | 49 | 107 | 58 | [KiCad-Benchmark/bm6](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 4 | `04_2L_bm7` | 2L | `legacy_2L` | 7 | 14 | 7 | [KiCad-Benchmark/bm7](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 5 | `05_2L_bm8` | 2L | `legacy_2L` | 56 | 134 | 78 | [KiCad-Benchmark/bm8](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 6 | `06_2L_bm11` | 2L | `legacy_2L` | 47 | 116 | 69 | [KiCad-Benchmark/bm11](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 7 | `07_2L_d1` | 2L | `legacy_2L` | 34 | 80 | 46 | [KiCad-Benchmark/d1](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 8 | `08_2L_d3` | 2L | `legacy_2L` | 48 | 96 | 48 | [KiCad-Benchmark/d3](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 9 | `09_2L_OtterIron_PRO_Top` | 2L | `holdout_2L` | 21 | 56 | 35 | [Jana-Marie/Otter-Iron-PRO](https://github.com/Jana-Marie/Otter-Iron-PRO) | `fd52f94682` | Unspecified (see upstream) |
| 10 | `10_2L_OtterIron_PRO_Bot` | 2L | `holdout_2L` | 30 | 83 | 53 | [Jana-Marie/Otter-Iron-PRO](https://github.com/Jana-Marie/Otter-Iron-PRO) | `fd52f94682` | Unspecified (see upstream) |
| 11 | `11_2L_OtterIron_Devkit` | 2L | `holdout_2L` | 44 | 120 | 76 | [Jana-Marie/Otter-Iron-PRO](https://github.com/Jana-Marie/Otter-Iron-PRO) | `fd52f94682` | Unspecified (see upstream) |
| 12 | `12_2L_USB_conn` | 2L | `holdout_2L` | 7 | 14 | 7 | [Jana-Marie/Otter-Iron-PRO](https://github.com/Jana-Marie/Otter-Iron-PRO) | `fd52f94682` | Unspecified (see upstream) |
| 13 | `13_2L_jlink_tagConnect_v4` | 2L | `holdout_2L` | 18 | 51 | 33 | [Fescron/universal-jlink-adapter](https://github.com/Fescron/universal-jlink-adapter) | `2e174e3fc6` | [CERN-OHL-1.2](LICENSES/Fescron__universal-jlink-adapter/0_LICENCE.md) |
| 14 | `14_2L_Hydra_Base` | 2L | `holdout_2L` | 9 | 20 | 11 | [Hydra-Designs/project-hydra-meshtastic-pcb](https://github.com/Hydra-Designs/project-hydra-meshtastic-pcb) | `3ff34b532b` | [GPL-3.0](LICENSES/Hydra-Designs__project-hydra-meshtastic-pcb/0_LICENSE) |
| 15 | `15_2L_meshtastic_diy` | 2L | `holdout_2L` | 43 | 102 | 59 | [Hydra-Designs/project-hydra-meshtastic-pcb](https://github.com/Hydra-Designs/project-hydra-meshtastic-pcb) | `3ff34b532b` | [GPL-3.0](LICENSES/Hydra-Designs__project-hydra-meshtastic-pcb/0_LICENSE) |
| 16 | `16_2L_tomu` | 2L | `holdout_2L` | 18 | 39 | 19 | [im-tomu/tomu-hardware](https://github.com/im-tomu/tomu-hardware) | `82dee8e32e` | [CC-BY-SA-4.0](LICENSES/im-tomu__tomu-hardware/0_LICENSE) |
| 17 | `17_2L_Mini_Env_Sensor` | 2L | `holdout_2L` | 13 | 37 | 24 | [MbFredys/PCB-Mini-Environmental-Sensor](https://github.com/MbFredys/PCB-Mini-Environmental-Sensor) | `2066cfccaf` | [CERN-OHL-W-2.0](LICENSES/MbFredys__PCB-Mini-Environmental-Sensor/0_COPYING) |
| 18 | `18_2L_sduino_uno` | 2L | `holdout_2L` | 48 | 153 | 105 | [roybaer/sduino_uno](https://github.com/roybaer/sduino_uno) | `18932220d2` | Unspecified (see upstream) |
| 19 | `19_2L_cmio` | 2L | `holdout_2L` | 68 | 149 | 81 | [deltabeard/cmio](https://github.com/deltabeard/cmio) | `7d47aa9f54` | [TAPR-OHL-1.0](LICENSES/deltabeard__cmio/0_LICENSE) |
| 20 | `20_2L_GB_MBCTEST` | 2L | `large_2L` | 90 | 216 | 126 | [Gekkio/gb-hardware](https://github.com/Gekkio/gb-hardware) | `b5ade559bd` | [CC-BY-4.0](LICENSES/Gekkio__gb-hardware/0_LICENSE) |
| 21 | `21_2L_DonConIO` | 2L | `large_2L` | 56 | 158 | 102 | [ravinrabbid/DonCon2040](https://github.com/ravinrabbid/DonCon2040) | `f6edcc2edc` | [MIT](LICENSES/ravinrabbid__DonCon2040/0_LICENSE) |
| 22 | `22_4L_bm9` | 4L | `multi_4L` | 58 | 149 | 91 | [KiCad-Benchmark/bm9](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 23 | `23_4L_bm10` | 4L | `multi_4L` | 31 | 91 | 60 | [KiCad-Benchmark/bm10](https://github.com/aspdac-submission-pcb-layout/) | — | Public EDA benchmark (ASP-DAC 2021 / PCBBenchmarks) |
| 24 | `24_4L_STM32F103C8T6` | 4L | `multi_4L` | 45 | 99 | 54 | [Legacy/STM32F103C8T6](https://oshwlab.com) | — | Open-source reference board (OSHWLab/JLCEDA) |
| 25 | `25_4L_i2c_moist_sensor` | 4L | `multi_4L` | 14 | 45 | 31 | [Miceuz/i2c-moisture-sensor](https://github.com/Miceuz/i2c-moisture-sensor) | `c687328d2f` | [Apache-2.0](LICENSES/Miceuz__i2c-moisture-sensor/0_LICENSE) |
| 26 | `26_4L_soleil` | 4L | `multi_4L` | 25 | 87 | 62 | [protolux-electronics/soleil_hardware](https://github.com/protolux-electronics/soleil_hardware) | `8c7c922c1e` | [CERN-OHL-P-2.0](LICENSES/protolux-electronics__soleil_hardware/0_LICENSE) |
| 27 | `27_4L_bitaxeUltra` | 4L | `multi_4L` | 45 | 138 | 91 | [skot/bitaxe](https://github.com/skot/bitaxe) | `942bbd97aa` | [CERN-OHL-S-2.0](LICENSES/skot__bitaxe/0_LICENSE) |
| 28 | `28_4L_GB_LIVE32` | 4L | `multi_4L` | 74 | 192 | 115 | [Gekkio/gb-hardware](https://github.com/Gekkio/gb-hardware) | `b5ade559bd` | [CC-BY-4.0](LICENSES/Gekkio__gb-hardware/0_LICENSE) |
| 29 | `29_4L_dut_hub` | 4L | `multi_4L` | 242 | 559 | 317 | [Netlist-Studio/dut_hub_hw](https://github.com/Netlist-Studio/dut_hub_hw) | `a732fee79a` | [CERN-OHL-S-2.0](LICENSES/Netlist-Studio__dut_hub_hw/0_LICENSE.txt) |
| 30 | `30_6L_USB_to_GB_Ethernet` | 6L | `multi_6L` | 45 | 116 | 71 | [Recepkoca/USB_to_GB_Ethernet](https://github.com/Recepkoca/USB_to_GB_Ethernet) | — | See upstream repository |
| 31 | `31_6L_fuel_cell_monitor` | 6L | `multi_6L` | 46 | 125 | 79 | [SamirPatel333/fuel-cell-monitoring-pcb](https://github.com/SamirPatel333/fuel-cell-monitoring-pcb) | — | See upstream repository |
| 32 | `32_6L_CM4_Edge_AI_Carrier` | 6L | `multi_6L` | 47 | 105 | 58 | [shyver/CM4-Edge-AI-Carrier](https://github.com/shyver/CM4-Edge-AI-Carrier) | — | See upstream repository |
| 33 | `33_6L_holter_ecg` | 6L | `multi_6L` | 169 | 499 | 330 | [shriram-m/12-lead-holter-ecg](https://github.com/shriram-m/12-lead-holter-ecg) | — | See upstream repository |
| 34 | `34_6L_spartan6_saturn` | 6L | `multi_6L` | 254 | 591 | 337 | [frontcover/spartan6-6layer](https://github.com/frontcover/spartan6-6layer) | — | See upstream repository |

## Upstream References

- **PCBBenchmarks (ASP-DAC 2021)**: T.-C. Lin, D. Merrill, Y.-Y. Wu, C. Holtz, and C.-K. Cheng, *"A Unified Printed Circuit Board Routing Algorithm with Complicated Constraints and Differential Pairs,"* in *Proc. 26th Asia and South Pacific Design Automation Conference (ASP-DAC)*, 2021, pp. 170–175. Repository: <https://github.com/aspdac-submission-pcb-layout/>.
- **Open-Source Hardware Repositories**: Individual GitHub repositories credited in the table above.
