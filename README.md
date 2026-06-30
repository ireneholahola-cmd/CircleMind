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

按开发时间排序：

| 阶段 | 文档 | 内容 |
|------|------|------|
| 01 思想准备 | [课程设计思想脉络](docs/01-思想准备/课程设计思想脉络.md) | 从「系统是什么」到韧性工程 |
| | [执行安排](docs/01-思想准备/执行安排.md) | 5天踏勘+设计+仿真时间表 |
| 02 计算器 | [设计决策](docs/02-计算器/设计决策.md) | grill-me 13条 |
| | [开发思想](docs/02-计算器/开发思想.md) | 一级/二阶数据、脚手架与房子 |
| | [架构与实现](docs/02-计算器/架构与实现.md) | 公式推导、数据流、信号流 |
| 03 模块化重构 | [模块开发指南](docs/03-模块化重构/模块开发指南.md) | 如何新增独立模块 |
| 04 扰动分析 | [设计决策](docs/04-扰动分析/设计决策.md) | grill-me 13条 |
| | [开发思想](docs/04-扰动分析/开发思想.md) | 韧性指标的工程意义 |
| 05 测试与文档 | [使用说明书](docs/05-测试与文档/使用说明书.md) | 每个按钮对应什么操作 |
| | [开发全记录](docs/05-测试与文档/开发全记录.md) | 完整时间线与提交说明 |
| | [测试文档](docs/05-测试与文档/测试文档.md) | 15个测试详解 |

## Tech Stack

Python 3.12 · PyQt5 · matplotlib · PyInstaller
