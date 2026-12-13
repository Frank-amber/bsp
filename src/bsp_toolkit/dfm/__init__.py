"""Mechanical & enclosure DFM calculators (IP67 O-ring, snap-fit, mold draft)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict


PLASTIC_MATERIALS: Dict[str, Dict[str, float]] = {
    "ABS": {"modulus_mpa": 2200.0, "allowable_strain": 0.025},
    "PC": {"modulus_mpa": 2400.0, "allowable_strain": 0.040},
    "PC_ABS": {"modulus_mpa": 2300.0, "allowable_strain": 0.030},
    "PA66_GF30": {"modulus_mpa": 8500.0, "allowable_strain": 0.015},
    "POM": {"modulus_mpa": 2800.0, "allowable_strain": 0.035},
}


@dataclass(frozen=True)
class ORingCheckResult:
    compression_pct: float
    gland_fill_pct: float
    compression_ok: bool
    gland_fill_ok: bool
    overall_pass: bool
    notes: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "compression_pct": round(self.compression_pct, 2),
            "gland_fill_pct": round(self.gland_fill_pct, 2),
            "compression_ok": self.compression_ok,
            "gland_fill_ok": self.gland_fill_ok,
            "overall_pass": self.overall_pass,
            "notes": self.notes,
        }


def check_oring_gland(
    cord_diameter_mm: float,
    groove_depth_mm: float,
    groove_width_mm: float,
    min_comp_pct: float = 15.0,
    max_comp_pct: float = 30.0,
    max_fill_pct: float = 85.0,
) -> ORingCheckResult:
    """Validate static face-seal O-ring compression and gland fill ratio (e.g., IP67)."""
    if min(cord_diameter_mm, groove_depth_mm, groove_width_mm) <= 0:
        raise ValueError("All O-ring and groove dimensions must be > 0")
    compression_pct = ((cord_diameter_mm - groove_depth_mm) / cord_diameter_mm) * 100.0
    oring_area = math.pi * ((cord_diameter_mm / 2.0) ** 2)
    groove_area = groove_depth_mm * groove_width_mm
    fill_pct = (oring_area / groove_area) * 100.0

    comp_ok = min_comp_pct <= compression_pct <= max_comp_pct
    fill_ok = 55.0 <= fill_pct <= max_fill_pct
    overall = comp_ok and fill_ok

    issues = []
    if not comp_ok:
        issues.append(f"compression {compression_pct:.1f}% outside [{min_comp_pct}%, {max_comp_pct}%]")
    if not fill_ok:
        issues.append(f"gland fill {fill_pct:.1f}% outside [55%, {max_fill_pct}%]")
    notes = "PASS: Meets static IP67 gland targets." if overall else "FAIL: " + "; ".join(issues)

    return ORingCheckResult(
        compression_pct=compression_pct,
        gland_fill_pct=fill_pct,
        compression_ok=comp_ok,
        gland_fill_ok=fill_ok,
        overall_pass=overall,
        notes=notes,
    )


def calc_draft_offset(wall_height_mm: float, draft_angle_deg: float) -> Dict[str, float]:
    """Calculate single-side mold draft offset and total dimensional shift."""
    if wall_height_mm <= 0 or not (0.0 < draft_angle_deg < 45.0):
        raise ValueError("wall_height_mm must be > 0 and draft_angle_deg in (0, 45)")
    offset = wall_height_mm * math.tan(math.radians(draft_angle_deg))
    return {
        "wall_height_mm": round(wall_height_mm, 3),
        "draft_angle_deg": round(draft_angle_deg, 3),
        "single_side_offset_mm": round(offset, 4),
        "both_sides_total_mm": round(offset * 2.0, 4),
    }


def check_cantilever_snapfit(
    length_mm: float,
    thickness_mm: float,
    width_mm: float,
    deflection_mm: float,
    material: str = "PC_ABS",
    tapered: bool = True,
) -> Dict[str, object]:
    """Evaluate maximum bending strain and mating force for a cantilever snap-fit."""
    if min(length_mm, thickness_mm, width_mm, deflection_mm) <= 0:
        raise ValueError("Snap-fit dimensions and deflection must be > 0")
    key = material.upper()
    if key not in PLASTIC_MATERIALS:
        raise ValueError(f"Unknown material '{material}'. Choose from: {list(PLASTIC_MATERIALS)}")
    props = PLASTIC_MATERIALS[key]
    # Tapered cantilever (half thickness at tip) reduces peak root strain by ~1.09 vs 1.5 factor
    k_strain = 1.09 if tapered else 1.5
    max_strain = (k_strain * thickness_mm * deflection_mm) / (length_mm ** 2)
    allowable = props["allowable_strain"]
    safety_factor = allowable / max_strain if max_strain > 0 else float("inf")

    # Deflection force F = E * b * h^3 * y / (4 * L^3) (N, with MPa = N/mm^2)
    e_mpa = props["modulus_mpa"]
    force_n = (e_mpa * width_mm * (thickness_mm ** 3) * deflection_mm) / (4.0 * (length_mm ** 3))

    return {
        "material": key,
        "tapered": tapered,
        "max_strain_pct": round(max_strain * 100.0, 3),
        "allowable_strain_pct": round(allowable * 100.0, 3),
        "safety_factor": round(safety_factor, 2),
        "deflection_force_n": round(force_n, 2),
        "pass": max_strain <= allowable,
    }
