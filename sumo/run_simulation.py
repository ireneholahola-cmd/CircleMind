"""SUMO TraCI simulation runner — signal timing + data collection + GUI."""

import os
import sys

# Add SUMO tools to Python path
sys.path.insert(0, "P:/sumo/tools")

SUMO_BIN = "P:/sumo/bin/sumo-gui.exe"
SUMO_CFG = os.path.join(os.path.dirname(__file__), "cslg.sumocfg")


def check_traci():
    """Verify traci is available and start SUMO."""
    import traci
    traci.start([SUMO_BIN, "-c", SUMO_CFG, "--start"])
    return traci


def inspect_network(traci):
    """Print key network information."""
    tls_ids = traci.trafficlight.getIDList()
    print(f"={' Network Inspection ':=^60s}")
    print(f"  Traffic lights: {len(tls_ids)}")
    for tid in tls_ids:
        lanes = traci.trafficlight.getControlledLanes(tid)
        links = traci.trafficlight.getControlledLinks(tid)
        program = traci.trafficlight.getCompleteRedYellowGreenDefinition(tid)
        print(f"    TLS: {tid}")
        print(f"      Lanes: {len(lanes)}")
        print(f"      Links: {len(links)}")
        if program:
            p0 = program[0]
            print(f"      Program: {p0.programID}, {len(p0.phases)} phases")
    print(f"  Edges: {len(traci.edge.getIDList())}")
    print(f"  Junctions: {len(traci.junction.getIDList())}")
    print("=" * 62)


def configure_tls(traci, tls_id, green_ew, green_ns, yellow=3):
    """Configure a simple 2-phase fixed-time signal.

    Phase 0: EW green, Phase 1: NS green.
    Each phase auto-sizes to the actual number of controlled lanes.
    """
    try:
        program = traci.trafficlight.getCompleteRedYellowGreenDefinition(tls_id)
    except Exception:
        print(f"  TLS {tls_id}: cannot read program, skipping")
        return False

    if not program:
        print(f"  TLS {tls_id}: no existing program, skipping")
        return False

    # Use existing program's state string length as reference
    p0 = program[0]
    if not p0.phases:
        return False
    ref_state = p0.phases[0].state
    n_signals = len(ref_state)
    half = max(n_signals // 2, 1)

    ew_phase = "G" * half + "r" * (n_signals - half)
    ns_phase = "r" * half + "G" * (n_signals - half)
    yellow_phase = "y" * n_signals

    logic = traci.trafficlight.Logic(
        programID="manual",
        type=0,  # fixed phase
        currentPhaseIndex=0,
        phases=[
            traci.trafficlight.Phase(duration=green_ew, state=ew_phase),
            traci.trafficlight.Phase(duration=yellow, state=yellow_phase),
            traci.trafficlight.Phase(duration=green_ns, state=ns_phase),
            traci.trafficlight.Phase(duration=yellow, state=yellow_phase),
        ],
        subParameter={},
    )
    traci.trafficlight.setCompleteRedYellowGreenDefinition(tls_id, logic)
    return True


def run_simulation(traci, duration=600):
    """Run simulation for duration seconds, collecting data."""
    step = 0
    dt = traci.simulation.getDeltaT()  # usually 1.0s

    vehicle_count = []
    mean_speed = []

    while step < duration:
        traci.simulationStep()
        step += dt

        if step % 60 == 0:
            veh_ids = traci.vehicle.getIDList()
            if veh_ids:
                speeds = [traci.vehicle.getSpeed(v) for v in veh_ids]
                vehicle_count.append(len(veh_ids))
                mean_speed.append(sum(speeds) / len(speeds))
            else:
                vehicle_count.append(0)
                mean_speed.append(0.0)

            print(f"  t={int(step):4d}s | vehicles: {vehicle_count[-1]:4d} | "
                  f"avg speed: {mean_speed[-1]:5.1f} m/s")

    return {"time": list(range(60, duration + 1, 60)),
            "vehicle_count": vehicle_count,
            "mean_speed": mean_speed}


def main():
    print("=" * 62)
    print("  CircleMind SUMO Simulation")
    print("=" * 62)

    # 1. Start SUMO
    print("\n[1/4] Starting SUMO...")
    t = check_traci()

    # 2. Inspect
    print("\n[2/4] Inspecting network...")
    inspect_network(t)

    # 3. Configure signals
    print("\n[3/4] Configuring traffic signals...")
    tls_ids = t.trafficlight.getIDList()
    if tls_ids:
        ok_count = 0
        for tid in tls_ids:
            if configure_tls(t, tid, green_ew=45, green_ns=35):
                ok_count += 1
        print(f"  Configured {ok_count}/{len(tls_ids)} TLS")
    else:
        print("  No TLS found, skipping signal config.")

    # 4. Run
    print(f"\n[4/4] Running simulation ({600}s)...")
    data = run_simulation(t, duration=600)

    t.close()
    print("\nSimulation complete.")
    print(f"  Max vehicles: {max(data['vehicle_count']) if data['vehicle_count'] else 0}")
    print(f"  Avg speed: {sum(data['mean_speed'])/len(data['mean_speed']):.1f} m/s"
          if data['mean_speed'] else "N/A")

    return data


if __name__ == "__main__":
    main()
