"""Inject a vehicle driving the full length of the arterial and back."""

import sys
sys.path.insert(0, "P:/sumo/tools")
import traci

SUMO_BIN = "P:/sumo/bin/sumo-gui.exe"
SUMO_CFG = "P:/claude/claudecode/CircleMind/sumo/cslg.sumocfg"

WEST_EDGE = "1460967115#18"
EAST_EDGE = "1531154239#0"


def main():
    print("=" * 64)
    print("  CircleMind — Arterial Green Wave Demo")
    print("=" * 64)

    traci.start([SUMO_BIN, "-c", SUMO_CFG, "--quit-on-end"])

    for _ in range(3):
        traci.simulationStep()

    # Find routes
    print(f"Finding route: {WEST_EDGE} → {EAST_EDGE}")
    route_ew = traci.simulation.findRoute(WEST_EDGE, EAST_EDGE)
    ew_edges = route_ew.edges
    print(f"  EW: {len(ew_edges)} edges, {route_ew.length:.0f}m")

    print(f"Finding return: {EAST_EDGE} → {WEST_EDGE}")
    route_we = traci.simulation.findRoute(EAST_EDGE, WEST_EDGE)
    we_edges = route_we.edges
    print(f"  WE: {len(we_edges)} edges, {route_we.length:.0f}m")

    # Round trip: go east, then back west (skip first WE edge to avoid duplicate)
    round_trip = list(ew_edges) + list(we_edges[1:] if len(we_edges) > 1 else we_edges)
    print(f"  Round trip: {len(round_trip)} edges total, ~{route_ew.length + route_we.length:.0f}m")

    traci.route.add("arterial_roundtrip", round_trip)
    traci.vehicle.add(
        vehID="greenwave",
        routeID="arterial_roundtrip",
        typeID="passenger",
        depart=15.0,
        departSpeed=12.5,
    )
    traci.vehicle.setMaxSpeed("greenwave", 14.0)

    # Track it
    traci.gui.trackVehicle("View #0", "greenwave")
    traci.gui.setZoom("View #0", 250)

    print(f"\nTracking 'greenwave' — round trip, {route_ew.length + route_we.length:.0f}m total")
    print(f"{'Time':>6} | {'Speed':>6} | {'Dist':>8} | {'Next TLS':>40} | {'State':>6}")
    print("-" * 95)

    step = 0
    last_log = -30
    passed_junctions = set()

    departed = False
    while step < 7200:
        traci.simulationStep()
        step += 1

        # Vehicle hasn't spawned yet, keep waiting
        if not departed:
            if "greenwave" in traci.vehicle.getIDList():
                departed = True
                print(f"  Vehicle spawned at t={step*0.05:.1f}s")
            else:
                continue

        if "greenwave" not in traci.vehicle.getIDList():
            print(f"\n  Vehicle arrived at t={step*0.05:.1f}s. Journey complete!")
            break

        if step - last_log >= 20:
            s = traci.vehicle.getSpeed("greenwave")
            d = traci.vehicle.getDistance("greenwave")
            t = step * 0.05
            tls_list = traci.vehicle.getNextTLS("greenwave")
            tls_info = ""
            tls_state = ""
            if tls_list:
                nearest = min(tls_list, key=lambda x: x[2])
                tls_info = nearest[0][:40]
                tls_state = nearest[3]
                if tls_state and tls_state[0] in ('G', 'g') and nearest[0] not in passed_junctions:
                    passed_junctions.add(nearest[0])
            print(f"  {t:5.1f}s | {s:5.1f} | {d:7.0f}m | {tls_info:<40} | {tls_state:>6}")
            last_log = step

    traci.close()
    print(f"\nDemo complete. Passed {len(passed_junctions)} unique TLS junctions in green.")


if __name__ == "__main__":
    main()
