"""绿波仿真：方案B 统一136s周期 + 等比缩放 + 相位差对齐 → 车队一路绿灯。"""

import sys, random
sys.path.insert(0, "P:/sumo/tools")
import traci

SUMO_BIN = "P:/sumo/bin/sumo-gui.exe"
SUMO_CFG = "P:/claude/claudecode/CircleMind/sumo/cslg.sumocfg"

WEST_EDGE = "1462083724#3-AddedOffRampEdge"
EAST_EDGE = "1462083724#23-AddedOnRampEdge"

DESIGN_SPEED = 11.11    # 35 km/h
COMMON_CYCLE = 136      # 方案B 公共周期

# ─── 方案B 优化配时 ───────────────────────────────────────────
EW_18 = "GGGggrrrrGGGggrrrr"; EW_18_Y = "yyyyyrrrryyyyyrrrr"
NS_18 = "rrrrrGGggrrrrrGGgg"; NS_18_Y = "rrrrryyyyrrrrryyyy"
EW_8  = "GGGGrrrr";           EW_8_Y  = "yyyyrrrr"
NS_8  = "rrrrGGGG";           NS_8_Y  = "rrrryyyy"
EW_C  = "rrrrGGGggrrrrGGGgg"; EW_C_Y  = "rrrryyyyyrrrryyyyy"
NS_C  = "GGggrrrrrGGggrrrrr"; NS_C_Y  = "yyyyrrrrryyyyrrrrr"

OPTIMIZED = {
    "cluster_12255743523_12255743524_12255743525_12255743526": {  # 汇金城
        "phases": [(EW_18, 71.0, 3.0), (EW_18, 27.0, 3.0), (NS_18, 29.0, 3.0)]
    },
    "cluster_12255743547_12255743548_12255743555_12255743556": {  # 花仙
        "phases": [(EW_18, 46.0, 3.0), (EW_18, 21.0, 3.0), (NS_18, 26.0, 3.0), (NS_18, 31.0, 3.0)]
    },
    "12255743503": {  # 金海
        "phases": [(EW_8, 26.0, 3.0), (EW_8, 23.0, 3.0), (NS_8, 50.0, 3.0), (NS_8, 25.0, 3.0)]
    },
    "cluster_12255743319_12255743320_12255743321_12255743324": {  # 兴业
        "phases": [(EW_18, 46.0, 3.0), (EW_18, 29.0, 3.0), (NS_18, 22.0, 3.0), (NS_18, 27.0, 3.0)]
    },
    "cluster_12255743381_12255743382_12255743383_12255743384": {  # 创合
        "phases": [(EW_C, 35.0, 3.0), (NS_C, 29.0, 3.0), (NS_C, 38.0, 3.0), (EW_C, 22.0, 3.0)]
    },
}

# 绿波相位差（行驶时间 = 间距 / 11.11 m/s）
CUMULATIVE_TRAVEL = {
    "cluster_12255743523_12255743524_12255743525_12255743526": 0.0,
    "cluster_12255743547_12255743548_12255743555_12255743556": 27.1,
    "12255743503": 52.8,
    "cluster_12255743319_12255743320_12255743321_12255743324": 83.7,
    "cluster_12255743381_12255743382_12255743383_12255743384": 107.8,
}

FLEET_SIZE = 8           # 绿波车队车辆数
FLEET_GAP = 2.0          # 车头时距（秒）
BG_INTERVAL = 15.0       # 背景车发车间隔


def deploy_optimized_timing(traci):
    """Replace TLS programs with 方案B optimized timing, then force phase to match offset."""
    deployed = 0
    for tls_id, cfg in OPTIMIZED.items():
        if tls_id not in traci.trafficlight.getIDList():
            print(f"  WARNING: TLS {tls_id} not found, skipping")
            continue

        offset = CUMULATIVE_TRAVEL.get(tls_id, 0.0)
        traci_phases = []
        for state, green, yellow in cfg["phases"]:
            y_state = "".join("y" if c in "Gg" else c for c in state)
            traci_phases.append(traci.trafficlight.Phase(
                duration=green, state=state, minDur=green, maxDur=green,
            ))
            traci_phases.append(traci.trafficlight.Phase(
                duration=yellow, state=y_state, minDur=yellow, maxDur=yellow,
            ))

        logic = traci.trafficlight.Logic(
            programID="greenwave", type=0, currentPhaseIndex=0,
            phases=traci_phases, subParameter={},
        )
        traci.trafficlight.setCompleteRedYellowGreenDefinition(tls_id, logic)
        traci.trafficlight.setProgram(tls_id, "greenwave")

        # Force the correct starting phase based on offset
        # At time t, cycle position = (t - offset) mod COMMON_CYCLE
        t_now = traci.simulation.getTime()
        cycle_pos = (t_now - offset) % COMMON_CYCLE
        # Find which phase covers this position
        cum = 0.0
        for idx, ph in enumerate(traci_phases):
            if cum + ph.duration > cycle_pos:
                traci.trafficlight.setPhase(tls_id, idx)
                # Set remaining duration so the phase ends at the right time
                remaining = cum + ph.duration - cycle_pos
                traci.trafficlight.setPhaseDuration(tls_id, remaining)
                break
            cum += ph.duration

        deployed += 1
        total = sum(p.duration for p in traci_phases)
        print(f"  {tls_id[:45]}  offset={offset:6.1f}s  phase={idx}  remaining={remaining:.1f}s  cycle={total:.0f}s")

    print(f"  Deployed: {deployed}/{len(OPTIMIZED)} TLS programs")
    return deployed


def main():
    print("=" * 64)
    print("  CircleMind — 方案B 绿波仿真（车队一路绿灯）")
    print("=" * 64)

    random.seed(42)

    # 1. Start SUMO
    print("\n[1/3] Starting SUMO...")
    traci.start([SUMO_BIN, "-c", SUMO_CFG, "--start", "--quit-on-end"])
    for _ in range(5):
        traci.simulationStep()

    # 2. Deploy optimized TLS
    print("\n[2/3] Deploying 方案B optimized signal timing...")
    deploy_optimized_timing(traci)

    # 3. Inject fleet + background vehicles
    print("\n[3/3] Injecting green wave fleet + background traffic...")

    route = traci.simulation.findRoute(WEST_EDGE, EAST_EDGE)
    print(f"  干线路径: {len(route.edges)} edges, {route.length:.0f}m")
    traci.route.add("gw_route", route.edges)

    # ―― 绿波车队（亮绿色，头车用显眼的形状）――
    traci.vehicletype.copy("passenger", "fleet_green")
    traci.vehicletype.setColor("fleet_green", (30, 220, 50, 255))
    traci.vehicletype.copy("passenger", "fleet_lead")
    traci.vehicletype.setColor("fleet_lead", (0, 255, 0, 255))
    traci.vehicletype.setShapeClass("fleet_lead", "truck")  # 头车用卡车形状，更显眼

    fleet_ids = []
    for i in range(FLEET_SIZE):
        vid = f"green_{i}"
        depart_time = 10.0 + i * FLEET_GAP  # 稍晚发车，确保绿波窗口已打开
        vtype = "fleet_lead" if i == 0 else "fleet_green"
        traci.vehicle.add(
            vehID=vid, routeID="gw_route", typeID=vtype,
            depart=depart_time, departSpeed=DESIGN_SPEED,
        )
        traci.vehicle.setSpeedMode(vid, 31)
        traci.vehicle.setMaxSpeed(vid, DESIGN_SPEED)
        fleet_ids.append(vid)

    # ―― 背景车辆（橙色）――
    traci.vehicletype.copy("passenger", "bg_orange")
    traci.vehicletype.setColor("bg_orange", (240, 150, 50, 255))
    next_bg = 15.0
    bg_count = 0

    # Camera: track lead vehicle of the fleet
    traci.gui.trackVehicle("View #0", "green_0")
    traci.gui.setZoom("View #0", 300)

    print(f"\n  绿色车队 × {FLEET_SIZE}（间隔 {FLEET_GAP}s）| 橙色背景车持续注入")
    print(f"  设计车速 {DESIGN_SPEED * 3.6:.0f} km/h | 公共周期 {COMMON_CYCLE}s | 相位差对齐")
    print(f"\n  {'Veh':>7} | {'Time':>5} | {'Speed':>5} | {'Signal':>45} | {'State':>6} | Note")
    print("-" * 115)

    step = 0
    departed_v = set()
    arrived_v = set()
    last_log = -12
    passed_green = {vid: set() for vid in fleet_ids}  # 每辆车绿灯通过的路口
    stop_logged = {vid: set() for vid in fleet_ids}

    while step < 7200:
        traci.simulationStep()
        step += 1
        t = step * 0.05

        # Periodically inject background vehicles
        if t >= next_bg and bg_count < FLEET_SIZE * 4:
            vid = f"bg_{bg_count}"
            traci.vehicle.add(
                vehID=vid, routeID="gw_route", typeID="bg_orange",
                depart=t, departSpeed=DESIGN_SPEED,
            )
            traci.vehicle.setSpeedMode(vid, 31)
            traci.vehicle.setMaxSpeed(vid, DESIGN_SPEED)
            next_bg = t + BG_INTERVAL + random.uniform(-2, 2)
            bg_count += 1

        # Track departed / arrived fleet vehicles
        for vid in fleet_ids:
            if vid in traci.vehicle.getIDList():
                departed_v.add(vid)
            elif vid in departed_v:
                arrived_v.add(vid)
        active = [v for v in fleet_ids if v in traci.vehicle.getIDList()]
        if len(arrived_v) == FLEET_SIZE:
            print(f"\n  全部 {FLEET_SIZE} 辆绿波车已到达，仿真结束 (t={t:.1f}s)")
            break

        if step - last_log >= 10:
            for vid in active:
                s = traci.vehicle.getSpeed(vid)
                tls_list = traci.vehicle.getNextTLS(vid)
                signal_id = "—"
                signal_state = "—"
                note = ""

                if tls_list:
                    nearest = min(tls_list, key=lambda x: x[2])
                    signal_id = nearest[0][:45]
                    signal_state = nearest[3] if nearest[3] else "—"
                    dist = nearest[2]

                    # Green wave detection
                    if s > 4.0 and signal_state and signal_state[0] in ('G', 'g') and dist < 30:
                        if signal_id not in passed_green[vid]:
                            passed_green[vid].add(signal_id)
                            note = "✦ GREEN WAVE!"

                    # Red light stop detection (should be rare!)
                    if s < 1.5 and dist < 60 and signal_state and signal_state[0] in ('r', 'R'):
                        if signal_id not in stop_logged[vid]:
                            stop_logged[vid].add(signal_id)
                            note = "✗ 遇红灯!"

                if note:
                    d = traci.vehicle.getDistance(vid)
                    print(f"  {vid:>7} | {t:4.0f}s | {s:4.1f} | {signal_id:<45} | {signal_state:>6} | {note}")

            last_log = step

    traci.close()

    # ―― Summary ――
    print(f"\n{'='*64}")
    print(f"  绿波仿真完成 — 车队一路绿灯")
    print(f"  公共周期: {COMMON_CYCLE}s | 设计车速: {DESIGN_SPEED * 3.6:.0f} km/h")
    print(f"  理论带宽: 26s (19.1%) | 车队长度: {(FLEET_SIZE - 1) * FLEET_GAP:.0f}s")
    print(f"\n  {'车辆':>7} | {'绿灯通过路口数':>12} | {'遇红灯':>6} | 评价")
    print(f"  {'—'*7} | {'—'*12} | {'—'*6} | {'—'*15}")
    for vid in fleet_ids:
        g = len(passed_green[vid])
        r = len(stop_logged[vid])
        if r == 0:
            judge = "✦ 完美绿波!"
        elif r <= 1:
            judge = "○ 基本顺畅"
        else:
            judge = "✗ 有断点"
        print(f"  {vid:>7} | {g:>12} | {r:>6} | {judge}")
    print(f"{'='*64}")


if __name__ == "__main__":
    main()
