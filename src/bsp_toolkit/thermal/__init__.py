"""Power-electronics switching/conduction loss & thermal network solver."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class SemiconductorSpec:
    """Electrical & thermal parameters for a MOSFET / SiC MOSFET / IGBT switch."""

    rds_on_25c_ohm: float       # On-resistance at 25 C (Ohm)
    rds_temp_coeff: float       # Temperature coefficient per C (e.g. 0.0045 for SiC, 0.007 for Si)
    e_on_mj: float              # Turn-on switching energy at rated V/I (mJ)
    e_off_mj: float             # Turn-off switching energy at rated V/I (mJ)
    v_ref_v: float              # Reference DC bus voltage for Eon/Eoff (V)
    i_ref_a: float              # Reference current for Eon/Eoff (A)
    r_th_jc_c_per_w: float      # Junction-to-case thermal resistance (C/W)
    tj_max_c: float = 150.0     # Maximum allowable junction temperature (C)


@dataclass(frozen=True)
class ThermalResult:
    """Steady-state thermal & loss breakdown."""

    conduction_loss_w: float
    switching_loss_w: float
    total_device_loss_w: float
    total_system_loss_w: float
    t_sink_c: float
    t_case_c: float
    t_junction_c: float
    thermal_margin_c: float
    within_limits: bool

    def to_dict(self) -> Dict[str, object]:
        return {
            "conduction_loss_w": round(self.conduction_loss_w, 3),
            "switching_loss_w": round(self.switching_loss_w, 3),
            "total_device_loss_w": round(self.total_device_loss_w, 3),
            "total_system_loss_w": round(self.total_system_loss_w, 3),
            "t_sink_c": round(self.t_sink_c, 2),
            "t_case_c": round(self.t_case_c, 2),
            "t_junction_c": round(self.t_junction_c, 2),
            "thermal_margin_c": round(self.thermal_margin_c, 2),
            "within_limits": self.within_limits,
        }


def estimate_switch_losses(
    spec: SemiconductorSpec,
    i_rms_a: float,
    v_bus_v: float,
    f_sw_hz: float,
    tj_c: float = 100.0,
    i_sw_avg_a: float | None = None,
) -> tuple[float, float]:
    """Return (conduction_loss_w, switching_loss_w) for a single switch."""
    if i_rms_a < 0 or v_bus_v < 0 or f_sw_hz < 0:
        raise ValueError("Electrical operating parameters must be non-negative")
    rds_t = spec.rds_on_25c_ohm * (1.0 + spec.rds_temp_coeff * (tj_c - 25.0))
    rds_t = max(rds_t, spec.rds_on_25c_ohm * 0.5)
    p_cond = (i_rms_a ** 2) * rds_t

    i_sw = i_sw_avg_a if i_sw_avg_a is not None else i_rms_a
    v_scale = v_bus_v / spec.v_ref_v if spec.v_ref_v > 0 else 1.0
    i_scale = i_sw / spec.i_ref_a if spec.i_ref_a > 0 else 1.0
    e_total_j = (spec.e_on_mj + spec.e_off_mj) * 1e-3 * v_scale * i_scale
    p_sw = e_total_j * f_sw_hz
    return p_cond, p_sw


def solve_thermal_network(
    spec: SemiconductorSpec,
    i_rms_a: float,
    v_bus_v: float,
    f_sw_hz: float,
    r_th_cs_c_per_w: float,
    r_th_sa_c_per_w: float,
    t_ambient_c: float = 40.0,
    num_switches: int = 6,
    max_iter: int = 40,
    tol_c: float = 1e-3,
) -> ThermalResult:
    """Iteratively solve coupled electro-thermal steady-state temperatures."""
    if num_switches < 1:
        raise ValueError("num_switches must be >= 1")
    tj = t_ambient_c + 20.0
    p_cond = p_sw = p_dev = p_sys = 0.0
    t_sink = t_case = tj

    for _ in range(max_iter):
        p_cond, p_sw = estimate_switch_losses(spec, i_rms_a, v_bus_v, f_sw_hz, tj_c=tj)
        p_dev = p_cond + p_sw
        p_sys = p_dev * num_switches
        t_sink = t_ambient_c + p_sys * r_th_sa_c_per_w
        t_case = t_sink + p_dev * r_th_cs_c_per_w
        tj_next = t_case + p_dev * spec.r_th_jc_c_per_w
        if abs(tj_next - tj) < tol_c:
            tj = tj_next
            break
        tj = 0.5 * tj + 0.5 * tj_next

    margin = spec.tj_max_c - tj
    return ThermalResult(
        conduction_loss_w=p_cond,
        switching_loss_w=p_sw,
        total_device_loss_w=p_dev,
        total_system_loss_w=p_sys,
        t_sink_c=t_sink,
        t_case_c=t_case,
        t_junction_c=tj,
        thermal_margin_c=margin,
        within_limits=margin >= 0.0,
    )


def estimate_forced_heatsink_rth(
    fin_count: int,
    fin_height_mm: float,
    fin_length_mm: float,
    channel_gap_mm: float,
    air_velocity_m_s: float,
    fin_thickness_mm: float = 2.0,
    k_metal_w_mk: float = 160.0,  # e.g., ADC12 ~96-110, 6063 Al ~200
) -> Dict[str, float]:
    """Estimate forced-convection heatsink R_th_sa (C/W) using flat-channel correlations."""
    if min(fin_count, fin_height_mm, fin_length_mm, channel_gap_mm, air_velocity_m_s) <= 0:
        raise ValueError("All geometric and airflow parameters must be > 0")

    # Air properties around 50 C
    nu_air = 1.80e-5    # m^2/s
    k_air = 0.028       # W/(m*K)
    pr_air = 0.705

    L = fin_length_mm * 1e-3
    H = fin_height_mm * 1e-3
    s = channel_gap_mm * 1e-3
    t = fin_thickness_mm * 1e-3

    dh = (2.0 * s * H) / (s + H)
    re = (air_velocity_m_s * dh) / nu_air

    if re < 2300.0:
        # Developing laminar channel flow (Sieder-Tate / Shah-London approx.)
        gz = (dh / L) * re * pr_air
        nu_nusselt = 7.54 + (0.03 * gz) / (1.0 + 0.016 * (gz ** (2.0 / 3.0)))
    else:
        # Turbulent Dittus-Boelter
        nu_nusselt = 0.023 * (re ** 0.8) * (pr_air ** 0.4)

    h_conv = nu_nusselt * k_air / dh
    # Fin efficiency (adiabatic tip)
    m = math.sqrt((2.0 * h_conv) / (k_metal_w_mk * t))
    mH = m * H
    eta_fin = math.tanh(mH) / mH if mH > 1e-6 else 1.0

    area_fins = fin_count * (2.0 * H * L)
    area_base = max(fin_count - 1, 1) * s * L
    effective_area = area_base + eta_fin * area_fins
    r_th_sa = 1.0 / (h_conv * effective_area)

    return {
        "reynolds": round(re, 1),
        "nusselt": round(nu_nusselt, 2),
        "h_conv_w_m2k": round(h_conv, 2),
        "fin_efficiency": round(eta_fin, 3),
        "effective_area_cm2": round(effective_area * 1e4, 2),
        "r_th_sa_c_per_w": round(r_th_sa, 4),
    }
