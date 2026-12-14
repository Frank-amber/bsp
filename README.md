# bsp — Embedded BSP Core & Power-Electronics Engineering Toolkit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](pyproject.toml)
[![C99](https://img.shields.io/badge/C-C99-555555.svg)](c_bsp/CMakeLists.txt)

An open-source, zero-dependency engineering toolkit combining portable **C99 embedded BSP core primitives** with **Python CLI calculators** for industrial motor drives, power electronics, and enclosure DFM verification.

面向嵌入式板级支持包（BSP）与工业变频/电力电子工程的轻量级开源工具集，包含无依赖的 **C99 嵌入式核心库** 与 **Python 工程计算 CLI**。

---

## Modules / 项目模块

| Module | Language | Description |
| :--- | :--- | :--- |
| `c_bsp/` | C99 (CMake) | Portable zero-allocation embedded primitives: lock-free SPSC ring buffer (`bsp_ringbuf`), CRC-16/MODBUS (`bsp_crc16`), and anti-windup filtered PID controller (`bsp_pid`). |
| `src/bsp_toolkit/modbus/` | Python 3.9+ | Modbus RTU frame builder (`0x03`/`0x04`/`0x06`/`0x10`), CRC-16 verifier, typed register-map decoder, and in-memory mock slave simulator. |
| `src/bsp_toolkit/thermal/` | Python 3.9+ | Coupled electro-thermal steady-state loss & junction-temperature solver for SiC/MOSFET switches plus forced-convection finned heatsink `R_th_sa` estimator. |
| `src/bsp_toolkit/dfm/` | Python 3.9+ | Mechanical & enclosure DFM checks: IP67 static O-ring gland compression/fill validator, mold draft offset calculator, and cantilever snap-fit strain/force checker. |

---

## Standalone Repositories / 独立模块仓库

Each core module is also maintained as an independent open-source repository:

- **[c-bsp-core](https://github.com/Frank-amber/c-bsp-core)** — Zero-allocation C99 embedded BSP primitives (ring buffer, CRC-16, anti-windup PID, EMA/median filters, wrap-around-safe soft timers).
- **[modbus-rtu-kit](https://github.com/Frank-amber/modbus-rtu-kit)** — Zero-dependency Python Modbus RTU codec, VFD register-map decoder, and mock slave CLI.
- **[power-thermal-calc](https://github.com/Frank-amber/power-thermal-calc)** — Coupled electro-thermal loss solver for SiC/MOSFET inverters and forced-convection heatsink estimator.
- **[enclosure-dfm-kit](https://github.com/Frank-amber/enclosure-dfm-kit)** — Mechanical enclosure DFM (IP67 O-ring, mold draft, snap-fit) and IPC-2221 PCB trace/clearance calculator.

---

## Quick Start / 快速开始

### 1. Python Toolkit & CLI

```bash
pip install -e .
```

Run directly via `bsp-cli` or `python -m bsp_toolkit`:

```bash
# Build & verify a Modbus RTU Read Holding Registers frame
bsp-cli modbus read --slave 1 --addr 0x0000 --count 10
bsp-cli modbus verify "01 03 00 00 00 0A C5 CD"

# Solve coupled electro-thermal junction temperature (6-switch inverter)
bsp-cli thermal solve --i-rms 15 --v-bus 540 --f-sw 16000 --rth-sa 0.22

# Estimate forced-convection heatsink thermal resistance
bsp-cli thermal heatsink --fins 16 --height 30 --length 140 --gap 5 --velocity 3.5

# Validate static IP67 O-ring gland compression and fill ratio
bsp-cli dfm oring --cord 2.5 --depth 1.95 --width 3.4

# Check cantilever snap-fit bending strain and mating force
bsp-cli dfm snapfit --length 16 --thickness 1.8 --width 6 --deflection 2.0 --material PC_ABS
```

### 2. C99 Embedded BSP Core (`c_bsp/`)

```bash
cmake -S c_bsp -B c_bsp/build
cmake --build c_bsp/build
ctest --test-dir c_bsp/build --output-on-failure
```

---

## Running Tests / 运行测试

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

---

## Contributing & Security

- Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting pull requests and running local checks.
- To report a security issue, see [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
