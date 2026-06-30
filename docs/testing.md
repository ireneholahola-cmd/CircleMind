# CircleMind 测试文档

## 测试策略

15 个单元测试 + 集成测试，覆盖三个层次：

| 层次 | 内容 | 位置 |
|------|------|------|
| 数据模型 | Phase、Intersection、Arterial 的序列化/反序列化 | `tests/test_engine.py` |
| 计算引擎 | 周期、偏移、绿波带宽、时距图数据 | `tests/test_engine.py` |
| E2E 集成 | UI 窗口创建、数据加载、计算触发、结果验证 | 命令行一次性脚本 |

## 如何运行

```bash
# 运行全部测试
python -m pytest tests/ -v

# 只运行某类测试
python -m pytest tests/ -v -k "band"
```

## 测试用例详解

### test_case_6.json 测试数据

6 交叉口经典教材例题（A~F）：

| 路口 | 累计里程 (m) | 绝对零点 (s) | 协调相位绿灯 (s) | 周期 (s) |
|------|-------------|-------------|-----------------|----------|
| A | 0 | 0.0 | 44 | 80 |
| B | 360 | 28.8 | 48 | 80 |
| C | 860 | 68.8 | 52 | 80 |
| D | 1110 | 8.8 | 52 | 80 |
| E | 1510 | 40.8 | 48 | 80 |
| F | 2110 | 68.8 | 52 | 80 |

所有路口绝对零点均按 v=12.5 m/s (45 km/h) 设置，使得 delta_i = 0（完美绿波）：
- B: 28.8 = 360/12.5 ✓
- C: 68.8 = 860/12.5 ✓
- D: 8.8 = 1110/12.5 mod 80 = 88.8 mod 80 ✓
- E: 40.8 = 1510/12.5 mod 80 = 120.8 mod 80 ✓
- F: 68.8 ≠ 2110/12.5 mod 80 = 60 → F 不完美对齐，导致带宽收窄到 32s（40%）

### 每个测试在验证什么

| 测试 | 验证内容 | 如果失败说明什么 |
|------|----------|-----------------|
| test_phase_total_time | Phase.total_time = green + yellow + all_red | 数据模型计算属性错误 |
| test_intersection_cycle_length | Intersection.cycle_length = sum(phase.total_time) | 周期求和逻辑错误 |
| test_arterial_common_cycle | 多路口取最大周期 | max() 调用错误或数据加载问题 |
| test_cycle_length | 独立函数 version 与模型属性一致 | 引擎与模型不同步 |
| test_coordination_phase_start | 协调相位为索引 0 时偏移为 0 | 基础情况处理错误 |
| test_coordination_phase_start_nonzero | 协调相位为索引 1 时偏移 = 前面相位时长 | phase_start 累加逻辑错误 |
| test_travel_time | 正常计算 + 距离 0 + 速度 0 | 除零保护缺失 |
| test_effective_offset | (zero + offset) % C | 取模逻辑错误 |
| test_through_band_up | 上行带宽 = 32s (40%) | 绿波带宽核心算法错误 |
| test_through_band_down | 下行方向正常计算不崩溃 | 下行方向处理 bug |
| test_through_band_offsets | A→B 行程时间 = 28.8s | 偏移表计算错误 |
| test_feasible_departure_nonempty | 当前数据能形成绿波 | 可行区间交叉逻辑错误 |
| test_time_space_data | 3 个周期的绿灯窗口 + 轨迹线 | 时距图数据生成错误 |
| test_time_space_data_empty | 空干线返回安全默认值 | 边界情况未处理 |
| test_roundtrip | to_dict → from_dict 完整闭环 | 序列化丢失数据 |

### 手工验证的方法

对测试数据，可以手工验算：
1. 间距 / 速度 = 行程时间：360/12.5 = 28.8 ✓
2. delta = (abs_zero - 行程时间) mod 80：对 A~E 均为 0 ✓
3. 带宽 = min(各路口绿灯) - delta 影响：最终 = 32（F 的 delta=60 使其有效绿灯仅 32s）✓

## 添加新测试

参照现有模式：

```python
def test_new_feature():
    """验证新功能的简短说明。"""
    # 1. 构造输入
    arterial = _load_fixture("test_case_6.json")
    # 2. 运行被测函数
    result = some_function(arterial)
    # 3. 断言预期结果
    assert result["key"] == expected_value
```

测试数据 JSON 放在 `tests/fixtures/` 下，用 `_load_fixture(name)` 加载。

## 已知的测试覆盖缺口

- 扰动分析模块暂未纳入 pytest（仅通过 E2E 脚本做过手动验证）
- UI 交互（按钮点击、表格编辑）未做自动化 UI 测试
- CSV 导出的文件内容精确比对未测试
- 大边界值（如 100 个路口、周期=0.001s）未覆盖
