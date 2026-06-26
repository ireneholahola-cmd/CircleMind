# 绿波协调计算

干线绿波协调控制的桌面计算工具。输入各路口信号配时、绝对零点、间距等一级数据，计算公共周期、相位差、绿波带宽，并生成时距图。

## 快速使用

双击 `绿波协调计算.exe` 打开。

1. **填数据**：干线名称 → 设计车速 → 添加交叉口 → 编辑各路口相位
2. **计算**：点「计算绿波」
3. **查看**：结果摘要 / 时距图 / 相位差详情
4. **保存**：文件 → 另存为 `.json`，下次直接打开

测试数据见 `tests/fixtures/test_case_6.json`，启动后直接「文件 → 打开」即可看到示例。

## 开发

```bash
pip install -r requirements.txt
python src/main.py          # 启动
python -m pytest tests/ -v  # 运行测试
```

打包 exe：
```bash
pyinstaller --onefile --windowed --name "绿波协调计算" src/main.py
```

## 项目结构

```
├── 绿波协调计算.exe          # 打包好的可执行文件
├── src/
│   ├── main.py              # 入口
│   ├── models/arterial.py   # 数据模型
│   ├── engine/green_wave.py # 计算引擎
│   ├── io/file_io.py        # JSON 读写
│   └── ui/                  # PyQt 界面
├── tests/                   # 单元测试 + 测试数据
├── docs/                    # 设计文档
└── requirements.txt
```

## 技术栈

Python 3.12 · PyQt5 · matplotlib · PyInstaller
