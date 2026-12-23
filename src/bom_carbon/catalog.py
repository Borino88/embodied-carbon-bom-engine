from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class MaterialFactor:
    """
    Open ICE-aligned lifecycle emission baselines (kgCO2e per kg of material).
      - a1_a3_mean: Cradle-to-gate virgin production intensity
      - a1_a3_cv: Relative std-dev across mill/plant energy mixes
      - c1_c4_deconstruction: Demolition, sorting, and short-haul processing
      - landfill_disposal: C4 landfill/incineration burden when unrecovered
      - reuse_reconditioning: Minor cleaning/testing/transport burden for direct reuse
      - recycling_process: Remelting/crushing burden for closed-loop recycling
      - recycling_substitution_ratio: Fraction of virgin A1-A3 displaced by recycled output
    """

    material_id: str
    display_name: str
    category: str
    a1_a3_mean: float
    a1_a3_cv: float
    c1_c4_deconstruction: float
    landfill_disposal: float
    reuse_reconditioning: float
    recycling_process: float
    recycling_substitution_ratio: float
    default_reuse_yield: float

    def to_dict(self) -> dict:
        return asdict(self)


MATERIAL_CATALOG: dict[str, MaterialFactor] = {
    m.material_id: m
    for m in (
        MaterialFactor(
            material_id="structural_steel_s355",
            display_name="Structural Steel Sections (S355 Hot-Rolled)",
            category="metals",
            a1_a3_mean=2.46,
            a1_a3_cv=0.11,
            c1_c4_deconstruction=0.045,
            landfill_disposal=0.015,
            reuse_reconditioning=0.14,
            recycling_process=0.62,
            recycling_substitution_ratio=0.92,
            default_reuse_yield=0.86,
        ),
        MaterialFactor(
            material_id="rebar_carbon_steel",
            display_name="Reinforcing Bar (Carbon Steel Rebar)",
            category="metals",
            a1_a3_mean=1.99,
            a1_a3_cv=0.13,
            c1_c4_deconstruction=0.055,
            landfill_disposal=0.015,
            reuse_reconditioning=0.22,
            recycling_process=0.58,
            recycling_substitution_ratio=0.90,
            default_reuse_yield=0.35,
        ),
        MaterialFactor(
            material_id="concrete_c30_37",
            display_name="Ready-Mix Structural Concrete (C30/37)",
            category="mineral",
            a1_a3_mean=0.132,
            a1_a3_cv=0.14,
            c1_c4_deconstruction=0.014,
            landfill_disposal=0.008,
            reuse_reconditioning=0.025,
            recycling_process=0.011,
            recycling_substitution_ratio=0.18,
            default_reuse_yield=0.20,
        ),
        MaterialFactor(
            material_id="glulam_structural_timber",
            display_name="Glued Laminated Timber (Glulam, excl. biogenic storage)",
            category="timber",
            a1_a3_mean=0.51,
            a1_a3_cv=0.15,
            c1_c4_deconstruction=0.028,
            landfill_disposal=0.34,
            reuse_reconditioning=0.075,
            recycling_process=0.09,
            recycling_substitution_ratio=0.45,
            default_reuse_yield=0.74,
        ),
        MaterialFactor(
            material_id="clay_facing_brick",
            display_name="Fired Clay Facing Brick",
            category="masonry",
            a1_a3_mean=0.213,
            a1_a3_cv=0.12,
            c1_c4_deconstruction=0.019,
            landfill_disposal=0.009,
            reuse_reconditioning=0.038,
            recycling_process=0.014,
            recycling_substitution_ratio=0.22,
            default_reuse_yield=0.62,
        ),
        MaterialFactor(
            material_id="float_glazing_igu",
            display_name="Double-Glazed Architectural IGU",
            category="envelope",
            a1_a3_mean=1.64,
            a1_a3_cv=0.13,
            c1_c4_deconstruction=0.040,
            landfill_disposal=0.018,
            reuse_reconditioning=0.19,
            recycling_process=0.78,
            recycling_substitution_ratio=0.68,
            default_reuse_yield=0.55,
        ),
        MaterialFactor(
            material_id="aluminum_extrusion_6063",
            display_name="Architectural Extruded Aluminum (6063 Curtainwall)",
            category="metals",
            a1_a3_mean=6.67,
            a1_a3_cv=0.16,
            c1_c4_deconstruction=0.050,
            landfill_disposal=0.020,
            reuse_reconditioning=0.26,
            recycling_process=0.84,
            recycling_substitution_ratio=0.94,
            default_reuse_yield=0.78,
        ),
        MaterialFactor(
            material_id="copper_conductor_c11000",
            display_name="Electrolytic Copper Busbar & Cabling (C11000)",
            category="metals",
            a1_a3_mean=3.81,
            a1_a3_cv=0.14,
            c1_c4_deconstruction=0.060,
            landfill_disposal=0.022,
            reuse_reconditioning=0.24,
            recycling_process=0.72,
            recycling_substitution_ratio=0.95,
            default_reuse_yield=0.82,
        ),
    )
}

VALID_PATHWAYS = ("direct_reuse", "closed_loop_recycling", "downcycling", "landfill")
