# CircleMind 模块开发指南

## 架构约定

```
src/
├── main.py                              # 入口：启动默认模块窗口
├── core/                                # 跨模块共享（只放数据和 IO，不放业务逻辑）
│   ├── models.py                        # Arterial, Intersection, Phase 数据类
│   └── io.py                            # JSON 读写 + CSV 导出
└── modules/
    ├── calculator/                      # 绿波计算器模块（首个模块，参考实现）
    │   ├── engine.py                    # 模块专有的计算逻辑
    │   └── ui/
    │       ├── window.py                # QMainWindow 主窗口
    │       ├── input_panel.py           # 输入组件
    │       ├── result_panel.py          # 输出组件
    │       └── time_space_widget.py     # 可视化组件
    └── perturbation/                    # 扰动分析模块（第二个模块）
        ├── engine.py
        └── ui/
            ├── window.py
            └── result_panel.py
```

## 核心原则

### 1. core/ 只放共享的纯数据和 IO

以下东西**不**应该进 core：
- 任何计算逻辑（属于对应模块的 engine.py）
- 任何 UI 组件（属于对应模块的 ui/）
- 任何业务语义（`through_band` 是绿波计算语义，不是通用逻辑）

以下东西**应该**进 core：
- 被至少两个模块共享的数据类
- 被至少两个模块共享的文件读写函数
- 被至少两个模块共享的通用工具函数

### 2. 模块之间可以 import，但不应互相修改

`perturbation/engine.py` 可以 `from src.modules.calculator.engine import through_band`——这是 import，不修改对方的代码。

但不应在 `perturbation/ui/` 里直接访问 `calculator/ui/` 的组件——UI 应该是完全独立的。

### 3. 每个模块有独立窗口

模块窗口通过计算器主窗口的「模块」菜单打开：

```python
# 在 calculator/ui/window.py 中
module_menu = menubar.addMenu("模块(&M)")
perturbation_action = QAction("扰动分析...", self)
perturbation_action.triggered.connect(self._on_open_perturbation)
module_menu.addAction(perturbation_action)
```

每个模块窗口是独立的 `QMainWindow` 子类，有自己的状态管理，有自己的菜单栏，不依赖其他模块窗口的存在。

## 如何添加一个新模块

假设你要加一个叫 `comparison` 的模块（现状 vs 优化方案对比工具）。

### Step 1：创建目录结构

```
src/modules/comparison/
├── __init__.py
├── engine.py                    # 对比计算逻辑
└── ui/
    ├── __init__.py
    ├── window.py                # QMainWindow
    ├── input_panel.py           # 输入组件
    └── result_panel.py          # 输出组件
```

### Step 2：写 engine.py

```python
"""Comparison calculation engine."""

from src.core.models import Arterial
from src.modules.calculator.engine import through_band

def compare_arterials(base: Arterial, compare: Arterial) -> dict:
    """Compare green wave metrics between two arterials."""
    up_base = through_band(base, "up")
    up_compare = through_band(compare, "up")
    # ... compute differences
    return {
        "cycle_diff": compare.common_cycle - base.common_cycle,
        "bandwidth_up_diff": up_compare["bandwidth_seconds"] - up_base["bandwidth_seconds"],
        # ...
    }
```

### Step 3：写 UI

参照 `src/modules/perturbation/ui/window.py` 的模式：
- 继承 `QMainWindow`
- `_setup_ui()` 创建布局
- `_connect_signals()` 绑定事件
- 使用 `src.core.io.load_arterial()` 加载 JSON 文件

### Step 4：注册到主窗口

在 `src/modules/calculator/ui/window.py` 的 `_setup_menu()` 中添加：

```python
comparison_action = QAction("方案对比...", self)
comparison_action.triggered.connect(self._on_open_comparison)
module_menu.addAction(comparison_action)
```

并添加 handler：

```python
def _on_open_comparison(self) -> None:
    from src.modules.comparison.ui.window import ComparisonWindow
    self._comparison_window = ComparisonWindow()
    self._comparison_window.show()
```

### Step 5：添加测试

在 `tests/` 下创建 `test_comparison.py`，参照 `test_engine.py` 的模式。

### Step 6：更新文档

- `docs/dev/development.md`：追加新模块的开发记录
- `docs/user_guide.md`：追加新模块的使用说明

## 数据模型的扩展约定

如果需要给 `Arterial` 或 `Intersection` 加新字段：

1. 在 `src/core/models.py` 中的对应 `@dataclass` 添加字段（给默认值以保持向后兼容）
2. 更新 `to_dict()` 和 `from_dict()` 方法
3. 确认所有现有测试仍然通过
4. 已有的 JSON 文件（如 `test_case_6.json`）不需要改动——缺失的字段会使用默认值

## 不做的模式

以下模式有意**不做**，等未来真正需要时再加：

- **模块注册机制**：目前只有 2 个模块，手动在菜单加一行即可。等有 5+ 个模块时再考虑自动发现。
- **抽象基类**：没有两个足够相似到需要提取基类的模块。等出现第三个「输入→计算→输出」模式的模块时再提取。
- **插件系统 / 热加载**：用户群体是个人，不需要第三方扩展。
- **模块间消息总线**：模块通过共享 core 数据模型和直接 import engine 函数来通信就够了。
