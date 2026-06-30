"""SUMO visualization — track a vehicle through the arterial and record green wave passage."""

import sys
sys.path.insert(0, "P:/sumo/tools")
import traci
import time

SUMO_BIN = "P:/sumo/bin/sumo-gui.exe"
SUMO_CFG = "P:/claude/claudecode/CircleMind/sumo/cslg.sumocfg"


def find_arterial_vehicle(traci, min_travel=200):
    """Find a vehicle that's traveling a long distance (likely on arterial)."""
    veh_ids = traci.vehicle.getIDList()
    if not veh_ids:
        return None

    best = None
    best_dist = 0
    for vid in veh_ids:
        try:
            dist = traci.vehicle.getDistance(vid)
            if dist > best_dist:
                best_dist = dist
                best = vid
        except Exception:
            pass

    if best_dist < min_travel:
        return None
    return best


def track_vehicle(traci, vehicle_id, duration=180):
    """Follow a vehicle and log signal states at each junction it passes."""
    traci.gui.setTrackVehicle(vehicle_id)
    traci.gui.setZoom("View #0", 200)  # zoom level

    print(f"\nFollowing vehicle: {vehicle_id}")
    print(f"{'Time':>6} | {'Speed':>6} | {'Junction':>45} | {'Signal':>8}")
    print("-" * 85)

    step = 0
    last_junction = None

    while step < duration and vehicle_id in traci.vehicle.getIDList():
        traci.simulationStep()
        step += 1

        speed = traci.vehicle.getSpeed(vehicle_id)
        road = traci.vehicle.getRoadID(vehicle_id)

        # Check if approaching a TLS junction
        upcoming_tls = traci.vehicle.getNextTLS(vehicle_id)
        junction_info = ""
        signal_info = ""

        if upcoming_tls:
            for tls in upcoming_tls:
                tls_id = tls[0]
                tls_dist = tls[2]
                tls_state = tls[3]
                if tls_dist < 100:  # within 100m of junction
                    junction_info = tls_id[:45]
                    signal_info = tls_state
                    if junction_info != last_junction:
                        last_junction = junction_info
                        print(f"  {step:4.0f}s | {speed:5.1f} | {junction_info:<45} | {signal_info:>8}")

    print("-" * 85)
    return step


def wait_for_vehicle(traci, timeout=600):
    """Run simulation until a suitable arterial vehicle appears."""
    step = 0
    while step < timeout:
        traci.simulationStep()
        step += 1

        vid = find_arterial_vehicle(traci)
        if vid:
            return vid, step

        if step % 30 == 0:
            n_veh = len(traci.vehicle.getIDList())
            print(f"  Waiting for arterial vehicle... ({n_veh} vehicles, t={step}s)")

    return None, step


def main():
    print("=" * 64)
    print("  CircleMind SUMO — Green Wave Vehicle Tracking")
    print("=" * 64)

    # 1. Start SUMO
    print("\n[1/3] Starting SUMO...")
    traci.start([SUMO_BIN, "-c", SUMO_CFG, "--quit-on-end"])

    # Let it initialize
    for _ in range(5):
        traci.simulationStep()

    # 2. Run until a good vehicle appears
    print("\n[2/3] Generating traffic and finding arterial vehicle...")
    vid, t = wait_for_vehicle(traci, timeout=300)

    if not vid:
        print("  No suitable vehicle found. Try increasing traffic density.")
        traci.close()
        return

    print(f"  Found vehicle {vid} at t={t}s (distance traveled: {traci.vehicle.getDistance(vid):.0f}m)")

    # 3. Track the vehicle
    print("\n[3/3] Tracking vehicle — watch the GUI!")
    tracked = track_vehicle(traci, vid, duration=200)

    arrived = vid not in traci.vehicle.getIDList()
    traci.close()
    print(f"\nTracked for {tracked}s. Vehicle {'arrived at destination' if arrived else 'still en route'}.")


if __name__ == "__main__":
    main()
