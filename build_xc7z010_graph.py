#!/usr/bin/env python3
"""
Build real XC7Z010 inter-tile switchbox connectivity graph summary directly from
PrjXRay zynq7/xc7z010/{tilegrid.json, tileconn.json} and segbits_int_{l,r}.db.
Run inside ebaz-openxc7 container where PRJXRAY_DB_DIR is set.
"""
import json
import os
from collections import Counter
from pathlib import Path


def main():
    base = Path(os.environ["PRJXRAY_DB_DIR"]) / "zynq7" / "xc7z010"
    tg = json.loads((base / "tilegrid.json").read_text())
    tc = json.loads((base / "tileconn.json").read_text())
    type_cnt = Counter(v["type"] for v in tg.values())
    int_tiles = [k for k, v in tg.items() if v["type"] in ("INT_L", "INT_R")]
    wire_pairs = sum(len(entry.get("wire_pairs", [])) for entry in tc)
    int_entries = [e for e in tc if any(t in ("INT_L", "INT_R") for t in e.get("tile_types", []))]
    int_wire_pairs = sum(len(e.get("wire_pairs", [])) for e in int_entries)

    print(f"Real XC7Z010 tilegrid: {len(tg):,} total tiles ({len(int_tiles):,} INT_L/INT_R switchbox tiles)")
    print(f"Top tile types: {type_cnt.most_common(8)}")
    print(f"Real XC7Z010 tileconn: {len(tc):,} tile-type pairs, {wire_pairs:,} inter-tile wire connections")
    print(f"INT_L/INT_R inter-tile entries: {len(int_entries):,}, {int_wire_pairs:,} inter-tile wire hops")

    out = Path("/work/tools/routing/xc7z010_real_graph_stats.json")
    out.write_text(json.dumps({
        "total_tiles": len(tg),
        "int_tiles": len(int_tiles),
        "tileconn_entries": len(tc),
        "total_inter_tile_wires": wire_pairs,
        "int_inter_tile_wires": int_wire_pairs,
        "top_tile_types": type_cnt.most_common(12),
    }, indent=2))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
