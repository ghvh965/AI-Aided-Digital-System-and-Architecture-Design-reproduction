"""maestro_lite: a from-scratch, simplified Python reproduction of the
MICRO 2019 MAESTRO analytical cost model (Kwon et al., arXiv:1805.02566).

Scope: see README.md.  Everything here is a *re-implementation* written from
the paper text + research/maestro_digest.md; where the paper is silent
(GetNumPSums / GetDelay / energy constants / omitted-directive inference)
the assumption is marked in the code and documented in README.md.
"""

from .directives import (
    SpatialMap,
    TemporalMap,
    Cluster,
    parse_dataflow,
    parse_directive,
    TABLE1_REUSE,
    TABLE2_HW_IMPL,
    table1_reuse,
    table2_hw_impl,
    fig4_directives,
    fig5_dataflows,
    fig6_directives,
    table3_dataflows,
    instantiate_dims,
)
from .model import (
    Layer,
    HwConfig,
    enumerate_mapping,
    mapping_to_table,
    reuse_classification,
    feature_map,
    evaluate_dataflow,
    algorithmic_max_reuse,
    one_d_conv_macs,
)
from .energy import DEFAULT_ENERGY, energy_breakdown, normalized_energy

__all__ = [
    "SpatialMap", "TemporalMap", "Cluster",
    "parse_dataflow", "parse_directive",
    "TABLE1_REUSE", "TABLE2_HW_IMPL", "table1_reuse", "table2_hw_impl",
    "fig4_directives", "fig5_dataflows", "fig6_directives", "table3_dataflows",
    "instantiate_dims",
    "Layer", "HwConfig", "enumerate_mapping", "mapping_to_table",
    "reuse_classification", "feature_map", "evaluate_dataflow",
    "algorithmic_max_reuse", "one_d_conv_macs",
    "DEFAULT_ENERGY", "energy_breakdown", "normalized_energy",
]
