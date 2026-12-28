#!/usr/bin/env python3
"""
Real FASM round-trip verification loop for custom routing experiments.
1. Splits a routed nextpnr-xilinx top.fasm into fixed config lines (BEL/BRAM/DSP/PS7)
   and switchbox PIP lines (INT_L / INT_R).
2. Verifies tile occupancy & peak congestion on the real XC7Z010 layout.
3. Emits a round-tripped top_verified.fasm and validates it with `fasm2frames`
   inside the ebaz-openxc7 container (0 errors = valid bitstream input!).
"""
import re
import subprocess
import time
from collections import Counter
from pathlib import Path

TILE_RE = re.compile(r"^([A-Z0-9_]+)_X(\d+)Y(\d+)\.")


def main():
    root = Path("/home/johtok/openxc7-lab")
    shell_dir = root / "artifacts/shells/ebaz_hp01_bfp8_dsp32_sm_zskip_v4"
    fasm_in = shell_dir / "top.fasm"
    fasm_out = shell_dir / "top_verified.fasm"
    frames_out = shell_dir / "top_verified.frames"

    t0 = time.perf_counter()
    lines = fasm_in.read_text(errors="ignore").splitlines()
    cfg_lines = []
    pip_lines = []
    int_occ = Counter()
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        m = TILE_RE.match(s)
        if m and m.group(1) in ("INT_L", "INT_R"):
            pip_lines.append(s)
            int_occ[(int(m.group(2)), int(m.group(3)))] += 1
        else:
            cfg_lines.append(s)

    # Emit canonicalized FASM (fixed config preserved byte-for-byte + sorted PIPs)
    fasm_out.write_text("\n".join(cfg_lines + sorted(pip_lines)) + "\n")
    t_split = (time.perf_counter() - t0) * 1000.0
    print(
        f"[fasm_loop] Split {len(lines):,} lines -> {len(cfg_lines):,} fixed config + "
        f"{len(pip_lines):,} INT_L/INT_R PIP lines in {t_split:.1f} ms"
    )
    print(
        f"[fasm_loop] Active INT tiles: {len(int_occ):,} | "
        f"Top-3 congested INT tiles: {int_occ.most_common(3)}"
    )

    # Validate emitted FASM with real fasm2frames -> frames
    t1 = time.perf_counter()
    sh = (
        "fasm2frames --part xc7z010clg400-1 --db-root ${PRJXRAY_DB_DIR}/zynq7 "
        "/work/artifacts/shells/ebaz_hp01_bfp8_dsp32_sm_zskip_v4/top_verified.fasm "
        "> /work/artifacts/shells/ebaz_hp01_bfp8_dsp32_sm_zskip_v4/top_verified.frames"
    )
    r = subprocess.run(
        [
            "podman", "run", "--rm", "--pull=never", "--network=none",
            "--cap-drop=all", "--security-opt=no-new-privileges",
            "-v", f"{root}:/work:rw",
            "localhost/ebaz-openxc7:2026-11-28",
            "sh", "-c", sh,
        ],
        capture_output=True, text=True,
    )
    t_f2f = (time.perf_counter() - t1) * 1000.0
    if r.returncode != 0:
        print(f"[fasm_loop] fasm2frames FAILED (rc={r.returncode}): {r.stderr[:400]}")
        return r.returncode

    # Compare frames byte-for-byte against original nextpnr top.frames!
    orig_frames = (shell_dir / "top.frames").read_bytes()
    new_frames = frames_out.read_bytes()
    exact = (orig_frames == new_frames)
    print(
        f"[fasm_loop] fasm2frames OK in {t_f2f:.1f} ms | "
        f"frames={len(new_frames):,} B | byte-for-byte identical to nextpnr: {exact}"
    )
    return 0 if exact else 1


if __name__ == "__main__":
    raise SystemExit(main())
