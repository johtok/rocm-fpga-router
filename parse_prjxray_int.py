#!/usr/bin/env python3
"""
Parse real PrjXRay segbits_int_l.db / segbits_int_r.db into a flat switchbox
wire-graph summary (unique wires, directed PIP edges, sink mux fan-in).
Run inside ebaz-openxc7 container where PRJXRAY_DB_DIR is set.
"""
import json
import os
from collections import Counter
from pathlib import Path


def parse_db(path: Path):
    wires = set()
    edges = []
    mux_deg = Counter()
    for ln in path.read_text().splitlines():
        if not ln.strip():
            continue
        tok = ln.split()[0]
        parts = tok.split(".")
        if len(parts) == 3:
            _, dst, src = parts
            wires.add(dst)
            wires.add(src)
            edges.append((src, dst))
            mux_deg[dst] += 1
    return wires, edges, mux_deg


def main():
    base = Path(os.environ["PRJXRAY_DB_DIR"]) / "zynq7"
    out = {}
    for name in ("segbits_int_l.db", "segbits_int_r.db"):
        wires, edges, mux_deg = parse_db(base / name)
        print(f"Real PrjXRay {name}: {len(wires)} unique wires, {len(edges)} directed PIP edges")
        print(f"  top-5 sink mux fan-in: {mux_deg.most_common(5)}")
        print(f"  sample PIPs (src->dst): {edges[:4]}")
        out[name] = {
            "wires": len(wires),
            "pip_edges": len(edges),
            "top_mux_fanin": mux_deg.most_common(10),
        }
    dst = Path("/work/tools/routing/prjxray_int_summary.json")
    dst.write_text(json.dumps(out, indent=2))
    print(f"Wrote {dst}")


if __name__ == "__main__":
    main()
