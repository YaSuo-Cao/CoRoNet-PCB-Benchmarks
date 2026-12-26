# CoRoNet-PCB-Benchmarks

A curated, uniformly preprocessed suite of **34 real-world multi-layer PCB routing benchmarks** spanning 2-layer, 4-layer, and 6-layer stackups, accompanying the paper:

> **CoRoNet: Collaborative Multi-Agent PCB Routing via Graph Neural Networks**  
> Jianhao Cao, Ning Xu, Hao Cai, Wenbo Zhao, Yuhuan Xia, Ruiyu Zhang, and Tun Li  
> *(Submitted to IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems)*

## Overview

Evaluating PCB autorouters fairly across heterogeneous tools (such as KiCad-based workflows, Freerouting, ELECTRA, OpenROAD PcbRouter, and neural/ML routers) requires standardized, unrouted board inputs with identical signal-net definitions and an objective physical Design Rule Check (DRC) backend.

This repository provides all **34 real-world multi-layer PCB benchmarks** evaluated in the CoRoNet paper, preprocessed uniformly via **KiCad 9.0.1** (`scripts/kicad_prep.py`):

1. **Copper stripping**: All existing copper tracks, vias, and non-keepout copper zones are removed while preserving board outlines (`Edge.Cuts`), keepout rule areas, component footprints, pads, and design rules.
2. **Unified signal-net filtering**: Power/ground nets (`GND`, `VCC`, `VDD`, `3V3`, `5V`, etc.) and single-pad/unconnected nets are uniformly cleared so every router faces the exact same set of signal-net connections.
3. **Multi-format export**: Each board is provided in three synchronized formats:
   - `boards/kicad_pcb/<id>.unrouted.kicad_pcb` — Native KiCad 9.0.1 board (used for KiCad DRC verification and JLC EDA / KiCad import).
   - `boards/specctra_dsn/<id>.dsn` — Specctra DSN (for Freerouting, ELECTRA, and DSN-compatible routers).
   - `boards/kicad5_pcb/<id>.kicad5.kicad_pcb` — Minimal KiCad 5.1.2 S-expression format (for OpenROAD PcbRouter).

## Benchmark Statistics

| Stackup | Designs | Signal Nets (Range / Total) | Signal Pads (Range / Total) | Connections (Range / Total) |
| :--- | :---: | :---: | :---: | :---: |
| 2-Layer | 21 | 7–93 / 812 | 14–216 / 1,985 | 7–126 / 1,171 |
| 4-Layer | 8 | 14–242 / 534 | 45–559 / 1,360 | 31–317 / 821 |
| 6-Layer | 5 | 45–254 / 561 | 105–591 / 1,436 | 58–337 / 875 |
| **Total** | **34** | **7–254 / 1,907** | **14–591 / 4,781** | **7–337 / 2,867** |

See [`SOURCES.md`](SOURCES.md) and [`manifest.json`](manifest.json) for per-board statistics, SHA-256 checksums, upstream repositories, commit hashes, and licenses.

## Repository Structure

```text
CoRoNet-PCB-Benchmarks/
├── README.md                  # Benchmark overview and evaluation instructions
├── SOURCES.md                 # Per-board provenance, attribution, and licensing table
├── LICENSE                    # MIT License (scripts, metadata, and documentation)
├── manifest.json              # Machine-readable metadata & SHA-256 checksums for all 34 boards
├── boards/
│   ├── kicad_pcb/             # 34 KiCad 9.0.1 unrouted boards (.unrouted.kicad_pcb)
│   ├── specctra_dsn/          # 34 Specctra DSN files (.dsn)
│   └── kicad5_pcb/            # 34 KiCad 5.1.2 minimal boards (.kicad5.kicad_pcb)
├── scripts/
│   └── kicad_prep.py          # Unified KiCad 9.0.1 preprocessing, route import, and DRC evaluation
└── LICENSES/                  # Verbatim upstream license texts where provided
```

## Usage & Unified KiCad 9.0.1 DRC Verification

All physical verification in the paper uses **KiCad 9.0.1** (`pcbnew` Python API + `kicad-cli`).

### 1. Evaluate a Specctra `.ses` routing output (e.g., Freerouting / ELECTRA)

```bash
python3 scripts/kicad_prep.py import-ses \
  --unrouted boards/kicad_pcb/23_4L_bm10.unrouted.kicad_pcb \
  --ses path/to/23_4L_bm10.ses \
  --out-pcb out/23_4L_bm10.routed.kicad_pcb \
  --out-drc out/23_4L_bm10.drc.json
```

### 2. Evaluate a KiCad routed board (e.g., OpenROAD PcbRouter)

```bash
python3 scripts/kicad_prep.py merge-tracks \
  --unrouted boards/kicad_pcb/23_4L_bm10.unrouted.kicad_pcb \
  --routed path/to/23_4L_bm10.routed.kicad_pcb \
  --out-pcb out/23_4L_bm10.merged.kicad_pcb \
  --out-drc out/23_4L_bm10.drc.json
```

### 3. Evaluate segment/via JSON routes (e.g., custom/neural routers)

```bash
python3 scripts/kicad_prep.py import-json \
  --unrouted boards/kicad_pcb/23_4L_bm10.unrouted.kicad_pcb \
  --routes-json path/to/23_4L_bm10.routes.json \
  --out-pcb out/23_4L_bm10.routed.kicad_pcb \
  --out-drc out/23_4L_bm10.drc.json
```

### 4. Re-preprocess a raw `.kicad_pcb` board from scratch

```bash
python3 scripts/kicad_prep.py prep \
  --input path/to/raw_board.kicad_pcb \
  --out-dir out/prep_board \
  --tag my_board
```

Each evaluation command prints a JSON summary containing wirelength (`wirelength_mm`), via count (`vias`), remaining unconnected connections (`unconnected_items`), and routing-related copper DRC violations (`routing_copper_violations`).

## Attribution & Licensing

- **Scripts, manifest, and documentation** in this repository are licensed under the [MIT License](LICENSE).
- **Preprocessed PCB files** in `boards/` originate from public EDA benchmarks (`PCBBenchmarks`, ASP-DAC 2021) and third-party open-source hardware repositories on GitHub. Each board retains its original copyright and upstream license; full provenance, commit hashes, and preserved license texts are documented in [`SOURCES.md`](SOURCES.md) and [`LICENSES/`](LICENSES/).
- These preprocessed routing inputs are shared solely for non-commercial academic benchmarking and reproducible research. Copyright holders who wish to adjust attribution or request removal of any board may open an issue or contact `caojianhao@nudt.edu.cn`.

## Citation

If you use this benchmark suite in your research, please cite our paper and the relevant upstream benchmark sources listed in [`SOURCES.md`](SOURCES.md):

```bibtex
@misc{coronet_pcb_benchmarks,
  title        = {{CoRoNet-PCB-Benchmarks}: A 34-Board Multi-Layer Real-World PCB Routing Benchmark Suite},
  author       = {Cao, Jianhao and Xu, Ning and Cai, Hao and Zhao, Wenbo and Xia, Yuhuan and Zhang, Ruiyu and Li, Tun},
  year         = {2026},
  howpublished = {\url{https://github.com/YaSuo-Cao/CoRoNet-PCB-Benchmarks}}
}
```
