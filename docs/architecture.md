# 绿波协调计算软件 · 架构与实现

## 一、设计边界

这款软件是一个**客观计算器**：给定各路口的一级数据（信号配时、绝对零点、间距），计算出绿波协调的全部二阶数据（相位差、带宽、时距图）。它不做优化、不涉及交通量——那是另一个问题。

边界的选择来自与设计者的一轮追问（见 `design.md`），每条决策都是明确、有理由的。

## 二、数据模型（`src/core/models.py`）

三层嵌套结构：

```
Arterial
├── name, direction_desc, design_speed
└── Intersection[]
    ├── name, distance, absolute_zero, coordination_phase_index
    └── Phase[]
        ├── name, flows[], green_time, yellow_time, all_red_time
        └── total_time (计算属性)
```

**设计要点**：

- `flows` 是 `List[str]` 而非 `str`——当前每个相位只放一个流向，但数据结构已预留多流向接口（对应设计决策第7条）
- `absolute_zero` 存储为秒数（float），界面支持 HH:MM:SS.sss 转换
- `coordination_phase_index` 指向干线直行方向对应的相位，决定了绿波计算以哪个绿灯窗口为基准
- 所有模型类实现 `to_dict()` / `from_dict()`，直接对应 JSON 序列化

## 三、计算引擎（`src/modules/calculator/engine.py`）

### 3.1 公共周期

$$ C = \max_i \left(\sum_{p \in \text{phases}_i} p.\text{total\_time}\right) $$

每个路口的周期是其所有相位（绿灯+黄灯+全红）之和，公共周期取最大值。

### 3.2 协调相位偏移

协调相位在周期内的起始位置：

$$ o_i = \sum_{k=0}^{\text{coord\_index}-1} \text{phase}_k.\text{total\_time} $$

即协调相位之前所有相位时长之和。

### 3.3 相位差计算

对于从路口 0 以速度 $v$ (m/s) 出发的车辆：

- 到达路口 $i$ 的时刻：$t_{\text{arrival}} = t_{\text{depart}} + D_i / v$
- 路口 $i$ 协调相位绿灯在第 $k$ 个周期的窗口：$[t_i + kC + o_i,\; t_i + kC + o_i + g_i]$

车辆在绿灯窗口内到达的条件等价于：

$$ (t_{\text{depart}} - \delta_i) \bmod C < g_i $$

其中 $\delta_i = (t_i + o_i - D_i/v) \bmod C$ 是该路口对出发时刻的"偏移"。

### 3.4 绿波带宽

每个路口定义了一个可行的出发时间区间（模 C）：

$$ \text{feasible}_i = \begin{cases}
[\delta_i, \delta_i + g_i] & \text{if } \delta_i + g_i \leq C \\
[\delta_i, C) \cup [0, \delta_i + g_i - C] & \text{otherwise}
\end{cases} $$

所有路口的可行区间的**交集**即为绿波带的出发窗口：

$$ \text{band} = \bigcap_i \text{feasible}_i $$

带宽（秒）= 交集的总长度，带宽百分比 = 带宽 / C × 100%。

实现上，用线段列表表示圆上的区间（处理跨周期边界的情况），通过迭代求交得到最终结果，时间复杂度 O(n × m²)，m 为中间线段数（实际 ≤ 2）。

### 3.5 时距图数据

`time_space_data()` 函数生成绘图所需的结构化数据：
- 各路口在若干周期内的绿灯起止时间（归一化到参考时刻）
- 绿波带边界对应的车辆出发轨迹线（上行/下行分别用实线/虚线）

绘图由 `TimeSpaceWidget`（matplotlib 嵌入 PyQt）完成：纵轴为时间、横轴为距离，绿灯段用绿色粗线表示，轨迹线叠加其上。

## 四、界面结构（`src/modules/calculator/ui/`）

```
┌──────────────────────────────────────────┐
│  菜单栏：文件（新建/打开/保存/另存为）       │
├──────────────────────────────────────────┤
│  输入区（上方）                             │
│  ┌─ 干线信息 ──────────────────────────┐  │
│  │ 名称 / 方向描述 / 设计车速           │  │
│  ├─ 交叉口列表（QTableWidget）──────────┤  │
│  │ 名称 │ 里程 │ 绝对零点 │ 协调相位    │  │
│  ├─ 相位编辑（选中交叉口的子表）─────────┤  │
│  │ 名称 │ 流向 │ 绿灯 │ 黄灯 │ 全红     │  │
│  ├─ [计算绿波] [清空] ──────────────────┤  │
├──────────────────────────────────────────┤
│  结果区（下方，QTabWidget）                 │
│  [结果摘要] [时距图] [相位差详情]          │
└──────────────────────────────────────────┘
```

信号流向：`InputPanel.calculate_requested(Arterial)` → `MainWindow._on_calculate()` → 调用计算引擎 → `ResultPanel.show_results(up, down, ts_data)`

## 六、扰动分析模块（`src/modules/perturbation/`）

### 6.1 速度-流量模型

扰动分析需要把「流量激增」转换为「速度下降」。两种可选模型：

**简化线性**：
$$ v = v_{\text{base}} \times (1 - k \times (m - 1)) $$

其中 $k$ 是衰减系数（默认 0.3），$m$ 是流量倍数。

**Greenshields**：
$$ v = \frac{v_f}{2}(1 + \sqrt{1 - q/q_{\max}}) $$

其中 $q_{\text{base}}$ 由 $v_{\text{base}}$ 反推：
$$ q_{\text{base}} = q_{\max} \times [1 - (2 v_{\text{base}}/v_f - 1)^2] $$

$q = m \times q_{\text{base}}$，当 $q \geq q_{\max}$ 时返回 None（过饱和，模型失效）。

### 6.2 扰动计算流程

```python
for each perturbation_value:
    modified = Arterial(name=a.name, design_speed=new_value, intersections=a.intersections)
    up = through_band(modified, "up")
    down = through_band(modified, "down")
    record(perturbation_value, up.bandwidth, down.bandwidth)
```

不修改原 Arterial 对象——每次创建新副本，只改 `design_speed`，`intersections` 共享引用（不修改，安全）。

### 6.3 韧性评分公式

**半衰阈值**：
$$ T_{0.5} = \min\{ p_i \mid \text{BW}(p_i) < 0.5 \times \text{BW}(p_0) \} $$

即带宽首次跌破基准值 50% 时的扰动强度 $p$。越高越韧。

**衰减面积**（归一化梯形积分）：
$$ A = \frac{1}{\text{BW}_0 \times (p_n - p_0)} \sum_{i=0}^{n-1} \frac{\text{BW}_i + \text{BW}_{i+1}}{2} \times (p_{i+1} - p_i) $$

$A \in [0, 1]$，越大越韧。

---

## 七、文件 IO（`src/core/io.py`）（`src/core/io.py`）

JSON 格式，UTF-8 编码。结构直接对应 `Arterial.to_dict()` 的输出。优点：
- 人可读写，文本编辑器可直接修改
- 可版本管理（git diff 友好）
- Python 标准库即支持，无第三方依赖
