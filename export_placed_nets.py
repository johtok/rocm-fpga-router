#!/usr/bin/env python3
"""
Extract real placed tile (x, y) geometry from a routed nextpnr-xilinx top.fasm
(e.g. 0xEBA200B7) to build an exact XC7Z010 tile-occupancy map and placed
net-segment benchmark for rocm-fpga-router / rust-pathfinder.
"""
import json
import re
from collections import Counter
from pathlib import Path

TILE_XY_RE = re.compile(r"^([A-Z0-9_]+)_X(\d+)Y(\d+)\.")


def extract_fasm_geometry(fasm_path: Path):
    tile_bits = Counter()
    tile_types = Counter()
    xs, ys = [], []
    for line in fasm_path.read_text(errors="ignore").splitlines():
        m = TILE_XY_RE.match(line)
        if not m:
            continue
        ttype, x, y = m.group(1), int(m.group(2)), int(m.group(3))
        tile_bits[(x, y)] += 1
        tile_types[ttype] += 1
        xs.append(x)
        ys.append(y)
    return tile_bits, tile_types, max(xs) + 1, max(ys) + 1


def main():
    shell_dir = Path("/home/johtok/openxc7-lab/artifacts/shells/ebaz_hp01_bfp8_dsp32_sm_zskip_v4")
    fasm_path = shell_dir / "top.fasm"
    out_json = Path("/home/johtok/openxc7-lab/tools/routing/b7_real_geometry.json")
    tile_bits, tile_types, w, h = extract_fasm_geometry(fasm_path)
    active_tiles = len(tile_bits)
    total_bits = sum(tile_bits.values())
    top_tiles = tile_bits.most_common(10)
    print(f"Real 0xEBA200B7 FASM grid: {w}x{h} ({active_tiles} active tiles, {total_bits:,} set PIP/config bits)")
    print(f"Top tile types: {tile_types.most_common(8)}")
    print(f"Hottest 5 tiles (x,y): {top_tiles[:5]}")
    payload = {
        "design": "ebaz_hp01_bfp8_dsp32_sm_zskip_v4",
        "width": w,
        "height": h,
        "active_tiles": active_tiles,
        "total_bits": total_bits,
        "top_tile_types": dict(tile_types.most_common(12)),
        "hot_tiles": [{"x": x, "y": y, "bits": b} for (x, y), b in tile_bits.most_common(2000)],
    }
    out_json.write_text(json.dumps(payload, indent=2))
    print(f"Wrote {out_json} ({out_json.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
