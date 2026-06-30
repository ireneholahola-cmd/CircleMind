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
│       ├── calculator/          # green wave calculator
│       │   ├── engine.py
│       │   └── ui/
│       └── perturbation/        # perturbation analysis
│           ├── engine.py
│           └── ui/
├── tests/                       # unit tests + fixtures
├── docs/                        # documentation (9 files)
└── requirements.txt
```

## Documentation

| Document | Content |
|----------|---------|
| [User Guide](docs/user_guide.md) | 软件操作说明书 — 每一步怎么点、每个数字什么意思 |
| [Architecture](docs/architecture.md) | 架构与实现 — 公式推导、数据流、信号流 |
| [Development](docs/development.md) | 开发全记录 — 时间线、每次提交做了什么事、为什么按这个顺序 |
| [Testing](docs/testing.md) | 测试文档 — 15 个测试各自验证什么、怎么手工验算、怎么加新测试 |
| [Module Guide](docs/module_guide.md) | 模块开发指南 — 怎么新增一个独立模块（6 步走） |
| [Design Decisions](docs/design.md) | 计算器 grill-me 13 条设计决策 |
| [Perturbation Design](docs/perturbation_design.md) | 扰动分析 grill-me 13 条设计决策 |
| [Philosophy](docs/philosophy.md) | 开发背后的根本想法 — 一级/二阶数据、客观计算器、脚手架与房子 |
| [Perturbation Thoughts](docs/perturbation_thoughts.md) | 扰动模块的思想脉络 — 韧性指标的工程意义 |

## Tech Stack

Python 3.12 · PyQt5 · matplotlib · PyInstaller
