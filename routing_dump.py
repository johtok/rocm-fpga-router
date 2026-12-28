#!/usr/bin/env python3
"""
Extract preplaced.txt & prerouted.txt from a nextpnr-xilinx --write routed.json
for real incremental frozen routing (-o preplaced=... -o prerouted=...).
Optionally leave a fraction (e.g. --unroute-pct 1.0) unfrozen to benchmark
real incremental re-routing speed!
"""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--routed-json", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--unroute-pct", type=float, default=0.0, help="Percent of nets to leave unrouted (for incremental test)")
    args = ap.parse_args()

    d = json.loads(Path(args.routed_json).read_text())
    mod = next(iter(d["modules"].values()))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    preplaced = []
    for cname, c in mod["cells"].items():
        bel = c.get("attributes", {}).get("NEXTPNR_BEL")
        if bel:
            preplaced.append(f"{cname}\t{bel}")

    routed_nets = []
    for nname, nd in mod["netnames"].items():
        rt = nd.get("attributes", {}).get("ROUTING")
        if rt:
            routed_nets.append((nname, rt))

    # Leave the last N nets unfrozen if requested (never unroute global clock/const)
    keep = len(routed_nets)
    if args.unroute_pct > 0.0:
        skip = max(1, int(len(routed_nets) * args.unroute_pct / 100.0))
        keep = max(0, len(routed_nets) - skip)
    prerouted = []
    for n, r in routed_nets[:keep]:
        parts = r.split(";")
        wires = []
        for i in range(0, len(parts), 3):
            w = parts[i]
            if w and not w.startswith("SITEWIRE/") and w.count("/") == 1:
                wires.append(w)
        if wires:
            prerouted.append(f"{n}\t" + " ".join(wires))

    (out_dir / "preplaced.txt").write_text("\n".join(preplaced) + "\n")
    (out_dir / "prerouted.txt").write_text("\n".join(prerouted) + "\n")
    print(
        f"Wrote {len(preplaced):,} preplaced cells & {len(prerouted):,}/{len(routed_nets):,} "
        f"prerouted nets ({100*len(prerouted)/max(1,len(routed_nets)):.1f}% frozen) -> {out_dir}"
    )


if __name__ == "__main__":
    main()
