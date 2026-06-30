"""SUMO visualization — track a vehicle through the arterial and record green wave passage."""

import sys
sys.path.insert(0, "P:/sumo/tools")
import traci
import time

SUMO_BIN = "P:/sumo/bin/sumo-gui.exe"
SUMO_CFG = "P:/claude/claudecode/CircleMind/sumo/cslg.sumocfg"


def find_arterial_vehicle(traci):
    """Find a vehicle that is approaching a TLS junction (on the arterial)."""
    veh_ids = traci.vehicle.getIDList()
    if not veh_ids:
        return None

    # Prefer vehicles approaching TLS
    for vid in veh_ids:
        try:
            upcoming = traci.vehicle.getNextTLS(vid)
            if upcoming:
                for tls in upcoming:
                    dist = tls[2]
                    if dist < 200 and dist > 10:  # approaching but not too close
                        return vid
        except Exception:
            pass

    # Fallback: pick vehicle that has traveled furthest
    best = None
    best_dist = 0
    for vid in veh_ids:
        try:
            dist = traci.vehicle.getDistance(vid)
            if dist > best_dist and dist > 300:
                best_dist = dist
                best = vid
        except Exception:
            pass
    return best


def track_vehicle(traci, duration=300):
    """Run simulation until a good arterial vehicle appears, then follow it."""
    traci.gui.setZoom("View #0", 300)

    print(f"\nRunning simulation, waiting for arterial vehicle...")
    print(f"{'Time':>6} | {'Speed':>6} | {'Junction':>45} | {'Signal':>8}")
    print("-" * 85)

    step = 0
    tracked_vid = None
    last_junction = None

    while step < duration:
        traci.simulationStep()
        step += 1

        # If not tracking yet, look for a candidate
        if tracked_vid is None:
            vid = find_arterial_vehicle(traci)
            if vid:
                tracked_vid = vid
                traci.gui.trackVehicle("View #0", tracked_vid)
                print(f"  Tracking vehicle {tracked_vid}")
            elif step % 60 == 0:
                n = len(traci.vehicle.getIDList())
                print(f"  t={step}s: {n} vehicles, still waiting...")
            continue

        # Check if vehicle still exists
        if tracked_vid not in traci.vehicle.getIDList():
            print(f"  Vehicle {tracked_vid} left the network at t={step}s")
            break

        speed = traci.vehicle.getSpeed(tracked_vid)

        # Check upcoming TLS
        try:
            upcoming = traci.vehicle.getNextTLS(tracked_vid)
            if upcoming:
                for tls in upcoming:
                    tls_id = tls[0]
                    tls_dist = tls[2]
                    tls_state = tls[3]
                    if tls_dist < 80:
                        if tls_id != last_junction:
                            last_junction = tls_id
                            signal_color = {"G": "GREEN", "g": "green", "r": "RED",
                                            "y": "YELLOW", "Y": "YELLOW"}.get(tls_state[0] if tls_state else "", tls_state)
                            print(f"  {step:4.0f}s | {speed:5.1f} | {tls_id[:48]:<48} | {signal_color:>8}")
        except Exception:
            pass

    print("-" * 85)
    return tracked_vid, step


def main():
    print("=" * 64)
    print("  CircleMind SUMO — Green Wave Vehicle Tracking")
    print("=" * 64)

    # 1. Start SUMO
    print("\n[1/2] Starting SUMO...")
    traci.start([SUMO_BIN, "-c", SUMO_CFG, "--quit-on-end"])
    print("\n[2/2] Running simulation and tracking arterial vehicle...")
    vid, tracked = track_vehicle(traci, duration=3600)

    traci.close()
    if vid:
        print(f"\nTracked vehicle {vid} for {tracked}s.")
    else:
        print(f"\nNo suitable vehicle found in {tracked}s.")


if __name__ == "__main__":
    main()
