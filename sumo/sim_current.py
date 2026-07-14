"""现状仿真：五个路口周期互质、零点不对齐 → 车队频繁遇红灯。"""

import sys, random
sys.path.insert(0, "P:/sumo/tools")
import traci

SUMO_BIN = "P:/sumo/bin/sumo-gui.exe"
SUMO_CFG = "P:/claude/claudecode/CircleMind/sumo/cslg.sumocfg"

WEST_EDGE = "1462083724#3-AddedOffRampEdge"
EAST_EDGE = "1462083724#23-AddedOnRampEdge"

DESIGN_SPEED = 11.11   # 40 km/h
FLEET_SIZE = 10         # 车队车辆数
BG_INTERVAL = 12.0      # 背景车发车间隔（秒）


def main():
    print("=" * 64)
    print("  CircleMind — 现状配时仿真（周期互质 · 频繁遇红灯）")
    print("=" * 64)

    random.seed(42)
    traci.start([SUMO_BIN, "-c", SUMO_CFG, "--start", "--quit-on-end"])
    for _ in range(5):
        traci.simulationStep()

    # Find route
    route = traci.simulation.findRoute(WEST_EDGE, EAST_EDGE)
    print(f"干线路径: {len(route.edges)} edges, {route.length:.0f}m")
    traci.route.add("arterial_ew", route.edges)

    # ―― 车队车辆（红色，醒目）――
    traci.vehicletype.copy("passenger", "fleet_red")
    traci.vehicletype.setColor("fleet_red", (220, 30, 30, 255))

    fleet_ids = []
    for i in range(FLEET_SIZE):
        vid = f"red_{i}"
        depart_time = 8.0 + i * random.uniform(6.0, 18.0)
        traci.vehicle.add(
            vehID=vid, routeID="arterial_ew", typeID="fleet_red",
            depart=depart_time, departSpeed=DESIGN_SPEED,
        )
        traci.vehicle.setSpeedMode(vid, 31)
        traci.vehicle.setMaxSpeed(vid, DESIGN_SPEED)
        fleet_ids.append(vid)

    # ―― 背景车辆（橙色，持续注入）――
    traci.vehicletype.copy("passenger", "bg_orange")
    traci.vehicletype.setColor("bg_orange", (240, 150, 50, 255))
    next_bg = 0.0
    bg_count = 0

    # Camera track first fleet vehicle
    traci.gui.trackVehicle("View #0", "red_0")
    traci.gui.setZoom("View #0", 300)

    print(f"\n  红色车队 × {FLEET_SIZE} | 橙色背景车持续注入")
    print(f"  设计车速 {DESIGN_SPEED * 3.6:.0f} km/h | 各路口周期互质 (111~136s)")
    print(f"\n  {'Veh':>6} | {'Time':>6} | {'Speed':>6} | {'Dist':>6} | {'Signal':>40} | {'State':>6} | Status")
    print("-" * 115)

    step = 0
    departed_v = set()     # 已发车的车辆ID
    arrived_v = set()      # 已到达（消失）的车辆ID
    last_log = -15
    fleet_stops = {vid: 0 for vid in fleet_ids}   # 每辆车红灯停车次数
    fleet_greens = {vid: 0 for vid in fleet_ids}  # 绿灯通过路口数
    stop_logged = {vid: set() for vid in fleet_ids}  # 避免重复计数
    green_logged = {vid: set() for vid in fleet_ids}

    while step < 7200:
        traci.simulationStep()
        step += 1
        t = step * 0.05

        # Periodically inject background vehicles
        if t >= next_bg and bg_count < FLEET_SIZE * 3:
            vid = f"bg_{bg_count}"
            traci.vehicle.add(
                vehID=vid, routeID="arterial_ew", typeID="bg_orange",
                depart=t, departSpeed=DESIGN_SPEED,
            )
            traci.vehicle.setSpeedMode(vid, 31)
            traci.vehicle.setMaxSpeed(vid, DESIGN_SPEED)
            next_bg = t + BG_INTERVAL + random.uniform(-3, 3)
            bg_count += 1

        # Track departed / arrived fleet vehicles
        for vid in fleet_ids:
            if vid in traci.vehicle.getIDList():
                departed_v.add(vid)
            elif vid in departed_v:
                arrived_v.add(vid)
        active = [v for v in fleet_ids if v in traci.vehicle.getIDList()]
        if len(arrived_v) == FLEET_SIZE:
            print(f"\n  全部 {FLEET_SIZE} 辆车已到达，仿真结束 (t={t:.1f}s)")
            break

        if step - last_log >= 10:
            for vid in active:
                s = traci.vehicle.getSpeed(vid)
                d = traci.vehicle.getDistance(vid)
                tls_list = traci.vehicle.getNextTLS(vid)
                signal_id = "—"
                signal_state = "—"
                note = ""

                if tls_list:
                    nearest = min(tls_list, key=lambda x: x[2])
                    signal_id = nearest[0][:40]
                    signal_state = nearest[3] if nearest[3] else "—"
                    dist = nearest[2]

                    # Red light stop detection
                    if s < 1.5 and dist < 60 and signal_state and signal_state[0] in ('r', 'R'):
                        sig_key = (vid, signal_id)
                        if sig_key not in stop_logged[vid]:
                            fleet_stops[vid] += 1
                            stop_logged[vid].add(sig_key)
                            note = "✗ 红灯停车!"

                    # Green light pass detection
                    if s > 4.0 and signal_state and signal_state[0] in ('G', 'g') and dist < 25:
                        sig_key = (vid, signal_id)
                        if sig_key not in green_logged[vid]:
                            fleet_greens[vid] += 1
                            green_logged[vid].add(sig_key)
                            note = "✓ 绿灯通过"

                if note:
                    print(f"  {vid:>6} | {t:5.0f}s | {s:5.1f} | {d:5.0f}m | {signal_id:<40} | {signal_state:>6} | {note}")

            last_log = step

    traci.close()

    # ―― Summary ――
    print(f"\n{'='*64}")
    print(f"  现状仿真完成 — 车队遭遇大量红灯")
    print(f"  {'车辆':>6} | {'红灯停车':>8} | {'绿灯通过':>8}")
    print(f"  {'—'*6} | {'—'*8} | {'—'*8}")
    total_stops = 0
    total_greens = 0
    for vid in fleet_ids:
        total_stops += fleet_stops[vid]
        total_greens += fleet_greens[vid]
        marker = " ← 频繁停车!" if fleet_stops[vid] >= 3 else ""
        print(f"  {vid:>6} | {fleet_stops[vid]:>8} | {fleet_greens[vid]:>8}{marker}")
    print(f"  {'—'*6} | {'—'*8} | {'—'*8}")
    print(f"  {'合计':>6} | {total_stops:>8} | {total_greens:>8}")
    print(f"  平均每车停车 {total_stops / FLEET_SIZE:.1f} 次")
    print(f"{'='*64}")


if __name__ == "__main__":
    main()
