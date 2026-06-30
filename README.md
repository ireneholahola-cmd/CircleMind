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

### 使用
| Document | Content |
|----------|---------|
| [User Guide](docs/user_guide.md) | 软件操作说明书 |

### 开发
| Document | Content |
|----------|---------|
| [Architecture](docs/dev/architecture.md) | 架构与实现 — 公式推导、数据流 |
| [Development](docs/dev/development.md) | 开发全记录 — 时间线、提交说明 |
| [Testing](docs/dev/testing.md) | 15 个测试详解、验算方法 |
| [Module Guide](docs/dev/module_guide.md) | 如何新增独立模块（6 步） |

### 设计决策
| Document | Content |
|----------|---------|
| [Calculator](docs/design/calculator.md) | 计算器 grill-me 13 条决策 |
| [Perturbation](docs/design/perturbation.md) | 扰动分析 grill-me 13 条决策 |

### 思想
| Document | Content |
|----------|---------|
| [Philosophy](docs/notes/philosophy.md) | 一级/二阶数据、脚手架与房子 |
| [Perturbation](docs/notes/perturbation.md) | 韧性指标的工程意义 |
| [Course Design](docs/notes/课程设计思想脉络.md) | 课程设计的完整思想脉络 |
| [Plan](docs/notes/plan.md) | 课程设计执行安排 |

## Tech Stack

Python 3.12 · PyQt5 · matplotlib · PyInstaller
