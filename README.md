# CircleMind

Desktop calculator for arterial green wave coordination. Input primary data (signal timing, absolute zero, spacing) and compute common cycle, phase offsets, green wave bandwidth, and time-space diagrams.

## Quick Start

Double-click `CircleMind.exe` to launch.

1. **Enter data**: arterial name -> design speed -> add intersections -> edit phases per intersection
2. **Calculate**: click "Calculate"
3. **Review**: Summary / Time-Space Diagram / Offset Details
4. **Save**: File -> Save As `.json`, reopen anytime

Sample data at `tests/fixtures/test_case_6.json` — File -> Open to see a working example.

## Development

```bash
pip install -r requirements.txt
python src/main.py          # launch
python -m pytest tests/ -v  # run tests
```

Build exe:

```bash
pyinstaller --onefile --windowed --name "CircleMind" src/main.py
```

## Project Structure

```
├── CircleMind.exe               # standalone executable
├── src/
│   ├── main.py                  # entry point
│   ├── core/                    # shared across modules
│   │   ├── models.py            # Arterial, Intersection, Phase
│   │   └── io.py                # JSON + CSV I/O
│   └── modules/
│       └── calculator/          # green wave calculator module
│           ├── engine.py        # calculation engine
│           └── ui/              # PyQt interface
├── tests/                       # unit tests + fixtures
├── docs/                        # design documents
└── requirements.txt
```

## Tech Stack

Python 3.12 · PyQt5 · matplotlib · PyInstaller
