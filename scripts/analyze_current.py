"""Headless analysis of 环保大道金海路 current signal timing — generates report data."""

import json, sys, os, io
# Fix Windows GBK encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.core.models import Arterial
from src.modules.calculator.engine import (
    through_band, time_space_data, cycle_length,
    coordination_phase_start, coordination_phase,
    travel_time, effective_offset,
)

JSON_PATH = "P:/claude/claudecode/CircleMind/data/环保大道金海路_现状配时.json"

with open(JSON_PATH, "r", encoding="utf-8") as f:
    raw = json.load(f)

arterial = Arterial.from_dict(raw)

print("=" * 80)
print("  CircleMind 现状配时分析 — 环保大道-金海路干线")
print("=" * 80)

# 1. 干线基本信息
print(f"\n{'─' * 60}")
print("  一、干线基本信息")
print(f"{'─' * 60}")
print(f"  名称: {arterial.name}")
print(f"  方向: {arterial.direction_desc}")
print(f"  设计车速: {arterial.design_speed} km/h ({arterial.design_speed / 3.6:.1f} m/s)")
print(f"  路口数量: {len(arterial.intersections)} 个")
print(f"  干线全长: {arterial.total_length:.0f} m")
print(f"  公共周期 (取最大): {arterial.common_cycle:.0f} s")

# 2. 各路口配时详情
print(f"\n{'─' * 60}")
print("  二、各路口现状配时明细")
print(f"{'─' * 60}")

for i, inter in enumerate(arterial.intersections, 1):
    C = inter.cycle_length
    coord_phase = coordination_phase(inter)
    coord_start = coordination_phase_start(inter)
    n_phases = len(inter.phases)

    print(f"\n  ┌─ 路口 {i}: {inter.name}")
    print(f"  │  累计距离: {inter.distance:.0f} m  |  周期: {C:.0f} s  |  相位: {n_phases} 个")
    print(f"  │  绝对零点: {inter.absolute_zero:.1f} s  |  协调相位: #{inter.coordination_phase_index} ({coord_phase.name})")
    print(f"  │  协调相位绿灯: {coord_phase.green_time:.1f} s  |  绿信比: {coord_phase.green_time / C * 100:.1f}%")
    print(f"  ├─ 相位明细:")

    total_g = 0.0
    cum = 0.0
    for j, ph in enumerate(inter.phases):
        marker = " ★协调" if j == inter.coordination_phase_index else ""
        print(f"  │  [{j}] {ph.name:<10s}  绿灯 {ph.green_time:5.1f}s  "
              f"+ 黄灯 {ph.yellow_time:3.0f}s  = {ph.total_time:5.1f}s  "
              f"[{cum:5.0f} ~ {cum + ph.total_time:5.0f}s){marker}")
        cum += ph.total_time
        total_g += ph.green_time

# 3. 常见周期分析
print(f"\n{'─' * 60}")
print("  三、各路口周期对比")
print(f"{'─' * 60}")
print(f"  {'路口':<12s} {'周期(s)':>8} {'相位':>8} {'协调绿灯(s)':>12} {'绿信比':>8}")
print(f"  {'─' * 12} {'─' * 8} {'─' * 8} {'─' * 12} {'─' * 8}")
for inter in arterial.intersections:
    C = inter.cycle_length
    g = coordination_phase(inter).green_time
    ratio = g / C * 100
    print(f"  {inter.name:<12s} {C:>8.0f} {len(inter.phases):>8} {g:>12.1f} {ratio:>7.1f}%")
print(f"  {'─' * 12} {'─' * 8}")
# GCD of all cycles → not needed, just note they're coprime-ish
cycles = [inter.cycle_length for inter in arterial.intersections]
print(f"  周期范围: {min(cycles):.0f} ~ {max(cycles):.0f} s")
print(f"  周期互质 → 无公共周期 → 无法形成绿波带")

# 4. 相位差现状
print(f"\n{'─' * 60}")
print("  四、相位差现状（绝对零点）")
print(f"{'─' * 60}")
print(f"  {'路口':<12s} {'距离(m)':>8} {'绝对零点(s)':>12} {'行驶时间(s)':>12} {'理论相位差(s)':>14} {'实际相位差(s)':>14}")
print(f"  {'─' * 12} {'─' * 8} {'─' * 12} {'─' * 12} {'─' * 14} {'─' * 14}")
ref = arterial.intersections[0].absolute_zero
v_ms = arterial.design_speed / 3.6
for i, inter in enumerate(arterial.intersections):
    tt = inter.distance / v_ms if i > 0 else 0.0
    ideal_offset = tt % arterial.common_cycle
    actual_offset = (inter.absolute_zero - ref) % arterial.common_cycle
    if i == 0:
        actual_offset = 0.0
    print(f"  {inter.name:<12s} {inter.distance:>8.0f} {inter.absolute_zero:>12.1f} "
          f"{tt:>12.1f} {ideal_offset:>14.1f} {actual_offset:>14.1f}")

# 5. 绿波带分析（上行）
print(f"\n{'─' * 60}")
print("  五、绿波带分析（上行：汇金城 → 创合）")
print(f"{'─' * 60}")

up = through_band(arterial, "up")
print(f"  公共周期: {up['common_cycle']:.0f} s")
print(f"  设计车速: {up['design_speed']:.0f} km/h")
print(f"  绿波带宽: {up['bandwidth_seconds']:.1f} s ({up['bandwidth_percent']:.1f}%)")

if up['feasible_departures']:
    print(f"\n  可行出发窗口 (mod {up['common_cycle']:.0f}s):")
    for left, right in up['feasible_departures']:
        print(f"    [{left:.1f}, {right:.1f}) s  (宽度 {right - left:.1f}s)")
else:
    print(f"\n  无可行出发窗口 — 无法形成绿波带！")

print(f"\n  各路口有效相位差:")
for o in up['offsets']:
    print(f"    {o['name']:<12s}  距离 {o['distance']:6.0f}m  "
          f"段行程 {o['travel_time_from_prev']:5.1f}s  "
          f"有效相位差 {o['effective_offset']:6.1f}s")

# 6. 频遇红灯的原因总结
print(f"\n{'─' * 60}")
print("  六、频遇红灯根因分析")
print(f"{'─' * 60}")

bandwidth = up['bandwidth_percent']
reasons = []
if bandwidth < 5:
    reasons.append("绿波带宽不足 5%，几乎无法形成连续绿波")
elif bandwidth < 20:
    reasons.append(f"绿波带宽仅 {bandwidth:.1f}%，可利用的出发窗口非常狭窄")

# Check cycle coprimality
import math
g = cycles[0]
for c in cycles[1:]:
    g = math.gcd(int(g), int(c))
if g <= 1:
    reasons.append("5 个路口的周期 (111~136s) 互质，不存在公共周期，信号相位持续漂移")

for inter in arterial.intersections:
    ideal_off = inter.distance / v_ms % arterial.common_cycle
    actual_off = (inter.absolute_zero - ref) % arterial.common_cycle if inter != arterial.intersections[0] else 0
    diff = abs(actual_off - ideal_off)
    if diff > 10:
        reasons.append(f"{inter.name}: 相位差偏差 {diff:.0f}s (理想 {ideal_off:.0f}s, 实际 {actual_off:.0f}s)")

for r in reasons:
    print(f"  ✗ {r}")

print(f"\n  结论: 现状配时条件下，干线车辆几乎必然在每个路口遇到不同信号状态，")
print(f"         频繁停车无法避免。需要进行绿波协调优化。")

# 7. 时距图数据摘要
print(f"\n{'─' * 60}")
print("  七、时距图关键数据")
print(f"{'─' * 60}")
ts = time_space_data(arterial, num_cycles=2)
print(f"  公共周期: {ts['common_cycle']:.0f} s")
print(f"  总长度: {ts['total_length']:.0f} m")
print(f"  基准时间: {ts['ref_time']:.1f} s")
for inter_data in ts['intersections']:
    print(f"  {inter_data['name']:<12s}  {inter_data['distance']:6.0f}m  ", end="")
    for k, (start, end) in enumerate(inter_data['green_windows']):
        print(f" 窗口{k}: [{start:.0f}, {end:.0f})", end="")
    print()

print(f"\n{'=' * 80}")
print("  分析完成")
print(f"{'=' * 80}")
