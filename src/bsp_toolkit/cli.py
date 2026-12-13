"""Unified command-line interface for bsp-toolkit."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from bsp_toolkit import __version__
from bsp_toolkit.dfm import calc_draft_offset, check_cantilever_snapfit, check_oring_gland
from bsp_toolkit.modbus import (
    build_read_registers,
    build_write_single_register,
    crc16_modbus,
    verify_frame,
)
from bsp_toolkit.thermal import (
    SemiconductorSpec,
    estimate_forced_heatsink_rth,
    solve_thermal_network,
)


def _cmd_modbus(args: argparse.Namespace) -> int:
    if args.modbus_cmd == "read":
        frame = build_read_registers(args.slave, args.addr, args.count, args.func)
        print(json.dumps({"hex": frame.hex(" ").upper(), "crc16": f"0x{crc16_modbus(frame[:-2]):04X}"}, indent=2))
        return 0
    if args.modbus_cmd == "write":
        frame = build_write_single_register(args.slave, args.addr, args.value)
        print(json.dumps({"hex": frame.hex(" ").upper(), "crc16": f"0x{crc16_modbus(frame[:-2]):04X}"}, indent=2))
        return 0
    if args.modbus_cmd == "verify":
        raw = bytes.fromhex(args.hex_frame.replace(" ", ""))
        ok = verify_frame(raw)
        print(json.dumps({"valid": ok, "length": len(raw)}, indent=2))
        return 0 if ok else 2
    return 1


def _cmd_thermal(args: argparse.Namespace) -> int:
    if args.thermal_cmd == "solve":
        spec = SemiconductorSpec(
            rds_on_25c_ohm=args.rds_on,
            rds_temp_coeff=args.temp_coeff,
            e_on_mj=args.e_on,
            e_off_mj=args.e_off,
            v_ref_v=args.v_ref,
            i_ref_a=args.i_ref,
            r_th_jc_c_per_w=args.rth_jc,
            tj_max_c=args.tj_max,
        )
        res = solve_thermal_network(
            spec=spec,
            i_rms_a=args.i_rms,
            v_bus_v=args.v_bus,
            f_sw_hz=args.f_sw,
            r_th_cs_c_per_w=args.rth_cs,
            r_th_sa_c_per_w=args.rth_sa,
            t_ambient_c=args.t_amb,
            num_switches=args.switches,
        )
        print(json.dumps(res.to_dict(), indent=2))
        return 0 if res.within_limits else 2
    if args.thermal_cmd == "heatsink":
        res = estimate_forced_heatsink_rth(
            fin_count=args.fins,
            fin_height_mm=args.height,
            fin_length_mm=args.length,
            channel_gap_mm=args.gap,
            air_velocity_m_s=args.velocity,
            fin_thickness_mm=args.thickness,
            k_metal_w_mk=args.k_metal,
        )
        print(json.dumps(res, indent=2))
        return 0
    return 1


def _cmd_dfm(args: argparse.Namespace) -> int:
    if args.dfm_cmd == "oring":
        res = check_oring_gland(args.cord, args.depth, args.width)
        print(json.dumps(res.to_dict(), indent=2))
        return 0 if res.overall_pass else 2
    if args.dfm_cmd == "draft":
        res = calc_draft_offset(args.height, args.angle)
        print(json.dumps(res, indent=2))
        return 0
    if args.dfm_cmd == "snapfit":
        res = check_cantilever_snapfit(
            length_mm=args.length,
            thickness_mm=args.thickness,
            width_mm=args.width,
            deflection_mm=args.deflection,
            material=args.material,
            tapered=not args.uniform,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["pass"] else 2
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bsp-cli",
        description="Embedded Board Support & Power-Electronics Engineering Toolkit",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # Modbus
    p_mod = sub.add_parser("modbus", help="Modbus RTU frame tools")
    m_sub = p_mod.add_subparsers(dest="modbus_cmd", required=True)
    m_read = m_sub.add_parser("read", help="Build a read registers frame (0x03/0x04)")
    m_read.add_argument("--slave", type=int, default=1)
    m_read.add_argument("--addr", type=lambda x: int(x, 0), required=True)
    m_read.add_argument("--count", type=int, default=1)
    m_read.add_argument("--func", type=lambda x: int(x, 0), default=0x03)

    m_write = m_sub.add_parser("write", help="Build a write single register frame (0x06)")
    m_write.add_argument("--slave", type=int, default=1)
    m_write.add_argument("--addr", type=lambda x: int(x, 0), required=True)
    m_write.add_argument("--value", type=lambda x: int(x, 0), required=True)

    m_ver = m_sub.add_parser("verify", help="Verify CRC-16 of a hex RTU frame")
    m_ver.add_argument("hex_frame", help="Hex bytes, e.g. '01 03 00 00 00 0A C5 CD'")
    p_mod.set_defaults(handler=_cmd_modbus)

    # Thermal
    p_th = sub.add_parser("thermal", help="Power-electronics loss & thermal calculators")
    t_sub = p_th.add_subparsers(dest="thermal_cmd", required=True)
    t_solve = t_sub.add_parser("solve", help="Solve coupled electro-thermal steady state")
    t_solve.add_argument("--rds-on", type=float, default=0.045, help="Rds(on) at 25C (Ohm)")
    t_solve.add_argument("--temp-coeff", type=float, default=0.0045)
    t_solve.add_argument("--e-on", type=float, default=0.35, help="Eon (mJ)")
    t_solve.add_argument("--e-off", type=float, default=0.20, help="Eoff (mJ)")
    t_solve.add_argument("--v-ref", type=float, default=600.0)
    t_solve.add_argument("--i-ref", type=float, default=20.0)
    t_solve.add_argument("--rth-jc", type=float, default=0.65)
    t_solve.add_argument("--tj-max", type=float, default=150.0)
    t_solve.add_argument("--i-rms", type=float, required=True)
    t_solve.add_argument("--v-bus", type=float, default=540.0)
    t_solve.add_argument("--f-sw", type=float, default=16000.0)
    t_solve.add_argument("--rth-cs", type=float, default=0.25)
    t_solve.add_argument("--rth-sa", type=float, default=0.20)
    t_solve.add_argument("--t-amb", type=float, default=40.0)
    t_solve.add_argument("--switches", type=int, default=6)

    t_hs = t_sub.add_parser("heatsink", help="Estimate forced-convection heatsink R_th_sa")
    t_hs.add_argument("--fins", type=int, required=True)
    t_hs.add_argument("--height", type=float, required=True, help="Fin height (mm)")
    t_hs.add_argument("--length", type=float, required=True, help="Fin flow length (mm)")
    t_hs.add_argument("--gap", type=float, required=True, help="Channel gap (mm)")
    t_hs.add_argument("--velocity", type=float, required=True, help="Air velocity (m/s)")
    t_hs.add_argument("--thickness", type=float, default=2.0)
    t_hs.add_argument("--k-metal", type=float, default=160.0)
    p_th.set_defaults(handler=_cmd_thermal)

    # DFM
    p_dfm = sub.add_parser("dfm", help="Mechanical enclosure DFM checks")
    d_sub = p_dfm.add_subparsers(dest="dfm_cmd", required=True)
    d_or = d_sub.add_parser("oring", help="Check IP67 static O-ring gland compression & fill")
    d_or.add_argument("--cord", type=float, required=True, help="O-ring cord diameter (mm)")
    d_or.add_argument("--depth", type=float, required=True, help="Groove depth (mm)")
    d_or.add_argument("--width", type=float, required=True, help="Groove width (mm)")

    d_dr = d_sub.add_parser("draft", help="Calculate injection mold draft offset")
    d_dr.add_argument("--height", type=float, required=True, help="Wall height (mm)")
    d_dr.add_argument("--angle", type=float, default=1.5, help="Draft angle (deg)")

    d_sf = d_sub.add_parser("snapfit", help="Check cantilever snap-fit strain & force")
    d_sf.add_argument("--length", type=float, required=True)
    d_sf.add_argument("--thickness", type=float, required=True)
    d_sf.add_argument("--width", type=float, required=True)
    d_sf.add_argument("--deflection", type=float, required=True)
    d_sf.add_argument("--material", default="PC_ABS")
    d_sf.add_argument("--uniform", action="store_true", help="Use uniform thickness instead of tapered")
    p_dfm.set_defaults(handler=_cmd_dfm)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    sys.exit(main())
