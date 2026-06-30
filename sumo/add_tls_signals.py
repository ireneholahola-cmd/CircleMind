"""Add traffic light signals to major junctions along the arterial."""

import xml.etree.ElementTree as ET


def load_net(path):
    tree = ET.parse(path)
    return tree, tree.getroot()


def add_tls(root, min_lanes=6):
    """Add TLS to all priority junctions with >= min_lanes incoming lanes."""
    existing = {tl.get('id') for tl in root.findall('.//tlLogic')}
    count = 0

    for j in root.findall('.//junction'):
        jid = j.get('id', '')
        jtype = j.get('type', '')
        inc_str = j.get('incLanes', '')
        lanes = inc_str.split()

        # Skip internal junctions, existing TLS, and small junctions
        if jtype != 'priority':
            continue
        if jid in existing:
            continue
        if len(lanes) < min_lanes:
            continue

        n = len(lanes)
        # Simple 4-phase: half green EW, half green NS
        half = max(n // 2, 1)
        green_time = 40
        yellow_time = 4

        phases_xml = [
            f'    <phase duration="{green_time}" state="{"G" * half + "r" * (n - half)}"/>\n',
            f'    <phase duration="{yellow_time}" state="{"y" * n}"/>\n',
            f'    <phase duration="{green_time}" state="{"r" * half + "G" * (n - half)}"/>\n',
            f'    <phase duration="{yellow_time}" state="{"y" * n}"/>\n',
        ]

        tl_xml = f'  <tlLogic id="{jid}" type="static" programID="0" offset="0">\n'
        tl_xml += ''.join(phases_xml)
        tl_xml += '  </tlLogic>\n'

        # Insert TLS before the junction element
        tl_elem = ET.fromstring(tl_xml.strip())
        # Add to root
        root.append(tl_elem)

        # Set junction type
        j.set('type', 'traffic_light')
        count += 1

    return count


def main():
    net_path = 'P:/claude/claudecode/CircleMind/sumo/cslg_cropped.net.xml'

    print("Loading network...")
    tree, root = load_net(net_path)

    print(f"  Adding TLS to priority junctions with 6+ lanes...")
    count = add_tls(root, min_lanes=6)
    print(f"  Added {count} new TLS signals")

    tree.write(net_path, encoding='utf-8', xml_declaration=True)

    # Verify
    tree2, root2 = load_net(net_path)
    all_tls = root2.findall('.//tlLogic')
    print(f"\nTotal TLS in network: {len(all_tls)}")
    for tl in all_tls[:12]:
        phases = list(tl)
        print(f"  {tl.get('id')}: {len(phases)} phases, state_len={len(phases[0].get('state','')) if phases else 0}")

    print(f"\nSaved to: {net_path}")


if __name__ == '__main__':
    main()
