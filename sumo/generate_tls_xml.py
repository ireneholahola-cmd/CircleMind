"""Generate tlLogic XML with correct state strings from netconvert."""

import json
import sys
sys.path.insert(0, "P:/sumo/tools")
import traci

JSON_PATH = "P:/claude/claudecode/CircleMind/data/环保大道金海路_现状配时.json"
OUT_PATH = "P:/claude/claudecode/CircleMind/sumo/tls_final.xml"

with open(JSON_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

ID_MAP = {
    "汇金城路口": "cluster_12255743523_12255743524_12255743525_12255743526",
    "花仙路口": "cluster_12255743547_12255743548_12255743555_12255743556",
    "金海路口": "12255743503",
    "兴业路口": "cluster_12255743319_12255743320_12255743321_12255743324",
    "创合工业园路口": "cluster_12255743381_12255743382_12255743383_12255743384",
}

# 1. Get default state strings from SUMO
print("Starting SUMO to read default state strings...")
traci.start(["P:/sumo/bin/sumo.exe", "-c", "P:/claude/claudecode/CircleMind/sumo/cslg.sumocfg",
             "--no-step-log", "--quit-on-end"])
for _ in range(5):
    traci.simulationStep()

default_states = {}
for name, tid in ID_MAP.items():
    prog = traci.trafficlight.getCompleteRedYellowGreenDefinition(tid)
    if prog and prog[0].phases:
        # Get EW state (phase 0) and NS state (phase 2) from default
        phases = prog[0].phases
        ew_state = phases[0].state
        ns_state = phases[2].state if len(phases) > 2 else phases[0].state
        n_lanes = len(ew_state)
        default_states[tid] = {
            "ew": ew_state,
            "ns": ns_state,
            "n_lanes": n_lanes,
            "default_phases": [(p.duration, p.state) for p in phases],
        }
        print(f"  {name}: {n_lanes} lanes, EW={ew_state}, NS={ns_state}")

traci.close()

# 2. Generate tlLogic XML
def yellow_state(state):
    return "".join("y" if c in "Gg" else c for c in state)

lines = []
lines.append('<!-- ============================================================ -->')
lines.append('<!-- Current-state tlLogic blocks with correct state strings -->')
lines.append('<!-- ============================================================ -->')
lines.append('')

for int_data in data["intersections"]:
    name = int_data["name"]
    tid = ID_MAP[name]
    phases = int_data["phases"]
    coord_idx = int_data["coordination_phase_index"]
    offset = int_data["absolute_zero"]

    if tid not in default_states:
        print(f"  WARNING: {tid} not found in network")
        continue

    ds = default_states[tid]
    ew_state = ds["ew"]
    ns_state = ds["ns"]
    ns_yellow = yellow_state(ns_state)
    ew_yellow = yellow_state(ew_state)

    # Build phases: map real phases to SUMO state strings
    xml_phases = []
    total = 0

    for pi, ph in enumerate(phases):
        g = ph["green_time"]
        y = ph["yellow_time"]
        flows = ph["flows"] if isinstance(ph["flows"], list) else [ph["flows"]]
        flows_str = " + ".join(flows)

        # Determine state: EW or NS?
        is_ew = any(kw in ph["name"] for kw in ["东西直行", "东西左转", "西进口", "东进口"])
        is_ns = any(kw in ph["name"] for kw in ["南北", "南进口", "北进口"])

        if is_ew:
            state = ew_state
            yellow = ew_yellow
        elif is_ns:
            state = ns_state
            yellow = ns_yellow
        else:
            state = ew_state
            yellow = ew_yellow

        marker = " ★协调" if pi == coord_idx else ""
        xml_phases.append(f'        <phase duration="{g}" state="{state}"/>')
        total += g

        if y > 0:
            xml_phases.append(f'        <phase duration="{y}" state="{yellow}"/>')
            total += y

    dur_parts = " + ".join(f"{p['green_time']}+{p['yellow_time']}" for p in phases)

    lines.append(f"    <!-- {name}  周期={total}s  相位={len(phases)}  协调=#{coord_idx}  零点={offset}s -->")
    lines.append(f'    <tlLogic id="{tid}" type="static" programID="current" offset="{offset}">')
    for xp in xml_phases:
        lines.append(xp)
    lines.append(f"    </tlLogic>")
    lines.append("")

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"\nWritten: {OUT_PATH}")
print("Paste these tlLogic blocks into cslg_cropped.net.xml, replacing the default ones.")
