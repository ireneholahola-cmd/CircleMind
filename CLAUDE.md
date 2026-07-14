# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

CircleMind — desktop arterial green wave coordination calculator for traffic engineering. PyQt5 GUI + matplotlib time-space diagrams. Input: signal timing, absolute zero offsets, intersection spacing. Output: common cycle, phase offsets, bidirectional green wave bandwidth, time-space diagrams.

## Commands

```bash
pip install -r requirements.txt   # matplotlib>=3.5.0, PyQt5>=5.15.0
python src/main.py                # launch the desktop app
python -m pytest tests/ -v        # run all tests (15 tests)
python -m pytest tests/test_engine.py -v  # single test file
pyinstaller --onefile --windowed --name "CircleMind" src/main.py  # build exe
```

## Architecture

### Data model (`src/core/models.py`)
Three immutable-style dataclasses form the shared data layer across all modules:
- **`Phase`** — name, flows (list of direction strings), green/yellow/all_red times. `total_time` computed property.
- **`Intersection`** — name, distance (cumulative from origin), absolute_zero (cycle start offset in seconds), coordination_phase_index, list of phases. `cycle_length` = sum of phase total_times.
- **`Arterial`** — name, direction_desc, design_speed (km/h), list of intersections. `common_cycle` = max intersection cycle length. All dataclasses have `to_dict()` / `from_dict()` for JSON round-trip.

### Module dependency graph
All modules depend on `core.models` for the data model. The calculator engine is the foundational computation layer — optimizer, perturbation, and safety_redundancy all call `through_band()` from it.

```
core/models.py   ←  shared by everything
core/io.py       ←  JSON save/load, CSV export (uses models)
calculator/engine.py  ←  green wave math (through_band, time_space_data)
optimizer/engine.py   ←  calls through_band() from calculator
perturbation/engine.py  ←  calls through_band() from calculator
safety_redundancy/engine.py  ←  calls through_band() from calculator
```

### Calculator engine (`src/modules/calculator/engine.py`)
Pure computation, no UI. Key functions:
- `through_band(arterial, direction)` — core algorithm: intersects feasible departure intervals across all intersections to compute green wave bandwidth. Returns bandwidth in seconds/percent, feasible departure windows, per-intersection offset details.
- `time_space_data(arterial, num_cycles)` — generates green window coordinates and band-edge trajectory lines for matplotlib rendering.
- `effective_offset(intersection, common_cycle)` — `(absolute_zero + phase_start_offset) % common_cycle`, the position of the coordination phase green start within the common cycle.

### Optimizer (`src/modules/optimizer/engine.py`)
Five optimization strategies, registered in `_METHODS` dict:
- **A: offset_only** — keep original greens, only realign absolute_zeros to form a green wave at design speed.
- **B: scale** — unify to common cycle, scale greens proportionally, align offsets.
- **C: heuristic** — unify cycle, favor arterial through phase, lane-count minimums for minor phases.
- **D: MAXBAND** (Little 1966) — enumerate 2^n sync/alternating modes + greedy ±5s local search, maximize `min(up, down)` bandwidth.
- **E: AM-BAND** — same search as MAXBAND but with asymmetric scoring: `α·up + (1-α)·down`.

`optimize(arterial, design_speed, method)` returns a dict with before/after bandwidth for both directions.

### Perturbation analysis (`src/modules/perturbation/engine.py`)
Runs `through_band()` under varying speed/flow scenarios to measure bandwidth degradation. Two speed-flow models: simplified linear decay and Greenshields. `resilience_metrics()` computes half-life (perturbation value where bandwidth drops below 50% of baseline) and decay area (normalized trapezoidal integral under bandwidth curve).

### Safety redundancy (`src/modules/safety_redundancy/engine.py`)
Detects independent north-south phases at each intersection and computes the safety-for-efficiency tradeoff when merging them into simultaneous phases. `merge_phase_pair()` creates a merged phase (max of the two green times), redistributes saved time to the coordination phase.

### Data wizard (`src/modules/data_wizard/ui/window.py`)
Guided form for creating arterial JSON files — no calculation logic, just UI + validation + save.

### I/O (`src/core/io.py`)
JSON save/load via `save_arterial()` / `load_arterial()`. CSV export for offsets and time-space data (UTF-8 BOM for Excel compatibility).

### UI pattern
Each module follows: `engine.py` (pure logic) + `ui/window.py` (QMainWindow) + optional `ui/` sub-widgets. The main window in `calculator/ui/window.py` is the app entry point — it hosts tabs for the calculator, optimizer, perturbation, and safety redundancy modules.

### Testing
pytest with JSON fixtures in `tests/fixtures/`. Test data: 6-intersection arterial (A-F), 2110m total, 80s common cycle, 45 km/h design speed. Tests verify engine math (cycle length, offset computation, through_band bandwidth, time-space data generation) and serialization round-trip.
