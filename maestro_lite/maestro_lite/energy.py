"""Relative energy model for maestro_lite.

The MAESTRO paper multiplies activity counts by Cacti base energies
(28 nm, 2 KB L1, 1 MB L2) but prints **no numeric energy constants**
(see research/maestro_digest.md section 3.4 / 4.7).  The values below are
therefore ASSUMPTIONS chosen to be in the usual ballpark for 28 nm SRAM /
MAC energy (cf. published accelerator energy tables): a MAC costs ~1 unit,
L1 reads ~1 unit (small local SRAM), L1 writes ~1.2, L2 reads ~6, L2 writes
~6.  They are NOT taken from the paper and only their relative size matters:
every result is reported normalised to the MAC energy of the C-P dataflow on
the same layer (as in the paper's Fig. 12 / Table 5).

Energy (in MAC-energy units) =
    macs * E_mac
  + (l1_rd_input + l1_rd_weight) * E_l1_rd
  + l1_wr * E_l1_wr
  + (l2_rd_input + l2_rd_weight + l2_rd_sum) * E_l2_rd
  + (l2_wr_sum) * E_l2_wr
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class EnergyConstants:
    e_mac: float = 1.0
    e_l1_rd: float = 1.0
    e_l1_wr: float = 1.2
    e_l2_rd: float = 6.0
    e_l2_wr: float = 6.0
    note: str = (
        "ASSUMED relative energies (28nm-like, NOT from the paper): "
        "E_mac=1.0, E_l1_rd=1.0, E_l1_wr=1.2, E_l2_rd=6.0, E_l2_wr=6.0"
    )


DEFAULT_ENERGY = EnergyConstants()


def energy_breakdown(counts: Dict[str, float], const: EnergyConstants = DEFAULT_ENERGY) -> Dict[str, float]:
    """Convert an access-count dictionary into energy components.

    `counts` must contain: macs, l1_rd_input, l1_rd_weight, l1_wr,
    l2_rd_input, l2_rd_weight, l2_rd_sum, l2_wr_sum.
    Returns component energies and the total (all in MAC-energy units).
    """
    e = {
        "mac": counts["macs"] * const.e_mac,
        "l1_rd": (counts["l1_rd_input"] + counts["l1_rd_weight"]) * const.e_l1_rd,
        "l1_wr": counts["l1_wr"] * const.e_l1_wr,
        "l2_rd": (counts["l2_rd_input"] + counts["l2_rd_weight"] + counts["l2_rd_sum"]) * const.e_l2_rd,
        "l2_wr": counts["l2_wr_sum"] * const.e_l2_wr,
    }
    e["total"] = sum(e.values())
    return e


def normalized_energy(breakdown: Dict[str, float], mac_ref: float) -> Dict[str, float]:
    """Normalise an energy breakdown by `mac_ref` (= MAC energy of C-P =
    number of MACs, since E_mac = 1)."""
    return {k: v / mac_ref for k, v in breakdown.items()}
