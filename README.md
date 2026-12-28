# rocm-fpga-router

ROCm GPU batched wavefront PathFinder router prototype with Prim MST (Steiner approx) decomposition for FPGA netlists.

Split out from [johtok/openxc7-lab](https://github.com/johtok/openxc7-lab).

## Measured Result (AMD BC-250 ROCm, `torch 2.15`)
- `7,286` real `0xEBA200B6`-scale nets → `23,146` Prim MST 2-pin edges (`170.4 ms` pure Python)
- HPWL: `425,739 → 128,878` (**`-69.7%` shorter**)
- Full GPU wavefront pass (`12` batches, `28` waves): **`220.06 ms` (`105,182 edges/s`)**
- Total (MST + GPU wave pass): **`390.5 ms`**
