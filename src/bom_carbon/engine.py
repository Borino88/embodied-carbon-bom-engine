from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from src.bom_carbon.catalog import MATERIAL_CATALOG, VALID_PATHWAYS


@dataclass(frozen=True)
class BomLineInput:
    element_id: str
    material_id: str
    mass_kg: float
    pathway: str = "direct_reuse"
    expected_recovery_yield: float | None = None
    condition_uncertainty: float = 0.08

    def validate(self) -> None:
        if not self.element_id.strip():
            raise ValueError("element_id cannot be empty")
        if self.material_id not in MATERIAL_CATALOG:
            raise ValueError(
                f"Unknown material_id '{self.material_id}'. Supported: {sorted(MATERIAL_CATALOG)}"
            )
        if self.mass_kg <= 0:
            raise ValueError(f"mass_kg must be positive (got {self.mass_kg} on {self.element_id})")
        if self.pathway not in VALID_PATHWAYS:
            raise ValueError(f"Unsupported pathway '{self.pathway}'. Valid: {VALID_PATHWAYS}")
        if self.expected_recovery_yield is not None and not (0.0 <= self.expected_recovery_yield <= 1.0):
            raise ValueError("expected_recovery_yield must lie in [0.0, 1.0]")
        if not (0.0 <= self.condition_uncertainty <= 0.40):
            raise ValueError("condition_uncertainty must lie in [0.0, 0.40]")


def assess_bom(
    items: list[BomLineInput],
    monte_carlo_draws: int = 2000,
    seed: int = 42,
) -> dict:
    """
    Evaluates a pre-demolition structural Bill of Materials across lifecycle modules:
      - Baseline linear demolition + virgin replacement burden (A1-A3 + C1-C4 landfill)
      - Selected circular pathway burden (C1-C4 + reconditioning/recycling) minus
        Module D avoided virgin production credit, propagated across Monte Carlo draws
        over emission-factor dispersion and recovery-yield uncertainty.
    """
    if not items:
        raise ValueError("Bill of Materials must contain at least one line item")
    if not (100 <= monte_carlo_draws <= 25000):
        raise ValueError("monte_carlo_draws must lie between 100 and 25,000")

    for item in items:
        item.validate()

    rng = np.random.default_rng(seed)
    total_linear_draws = np.zeros(monte_carlo_draws, dtype=np.float64)
    total_circular_draws = np.zeros(monte_carlo_draws, dtype=np.float64)
    total_avoided_draws = np.zeros(monte_carlo_draws, dtype=np.float64)

    total_mass_kg = 0.0
    diverted_mass_expected_kg = 0.0
    line_reports: list[dict] = []

    for item in items:
        mat = MATERIAL_CATALOG[item.material_id]
        mass = float(item.mass_kg)
        total_mass_kg += mass

        # Sample virgin A1-A3 factor (truncated positive normal)
        a1_a3_samples = np.maximum(
            0.01,
            rng.normal(loc=mat.a1_a3_mean, scale=mat.a1_a3_mean * mat.a1_a3_cv, size=monte_carlo_draws),
        )

        # Sample physical recovery yield fraction in [0, 1]
        mean_yield = (
            item.expected_recovery_yield
            if item.expected_recovery_yield is not None
            else (0.0 if item.pathway == "landfill" else mat.default_reuse_yield)
        )
        if item.pathway == "landfill":
            yield_samples = np.zeros(monte_carlo_draws, dtype=np.float64)
        else:
            yield_samples = np.clip(
                rng.normal(loc=mean_yield, scale=item.condition_uncertainty, size=monte_carlo_draws),
                0.0,
                0.99,
            )

        recovered_mass_samples = mass * yield_samples
        residual_landfill_mass = mass - recovered_mass_samples

        # Linear baseline: unrecovered demolition to landfill + full virgin A1-A3 replacement
        linear_kgco2e = mass * (a1_a3_samples + mat.c1_c4_deconstruction + mat.landfill_disposal)

        # Circular scenario burden + Module D avoided virgin credit
        if item.pathway == "direct_reuse":
            process_burden = (
                mass * mat.c1_c4_deconstruction
                + recovered_mass_samples * mat.reuse_reconditioning
                + residual_landfill_mass * mat.landfill_disposal
            )
            module_d_credit = recovered_mass_samples * a1_a3_samples * 0.97
        elif item.pathway == "closed_loop_recycling":
            process_burden = (
                mass * mat.c1_c4_deconstruction
                + recovered_mass_samples * mat.recycling_process
                + residual_landfill_mass * mat.landfill_disposal
            )
            module_d_credit = recovered_mass_samples * a1_a3_samples * mat.recycling_substitution_ratio
        elif item.pathway == "downcycling":
            process_burden = (
                mass * mat.c1_c4_deconstruction
                + recovered_mass_samples * (mat.recycling_process * 0.65)
                + residual_landfill_mass * mat.landfill_disposal
            )
            module_d_credit = recovered_mass_samples * a1_a3_samples * min(0.25, mat.recycling_substitution_ratio)
        else:  # landfill
            process_burden = mass * (mat.c1_c4_deconstruction + mat.landfill_disposal)
            module_d_credit = np.zeros(monte_carlo_draws, dtype=np.float64)

        # Net replacement-equivalent carbon footprint = virgin baseline + process - landfill_saved - module_d
        # Equivalently: burden of unrecovered virgin replacement + circular processing
        net_circular_kgco2e = (mass * a1_a3_samples) + process_burden - module_d_credit
        avoided_kgco2e = linear_kgco2e - net_circular_kgco2e

        total_linear_draws += linear_kgco2e
        total_circular_draws += net_circular_kgco2e
        total_avoided_draws += avoided_kgco2e
        diverted_mass_expected_kg += float(recovered_mass_samples.mean())

        p10, p50, p90 = np.percentile(avoided_kgco2e, [10, 50, 90])
        net_p10, net_p50, net_p90 = np.percentile(net_circular_kgco2e, [10, 50, 90])

        line_reports.append(
            {
                "element_id": item.element_id,
                "material_id": item.material_id,
                "material_name": mat.display_name,
                "pathway": item.pathway,
                "mass_kg": round(mass, 2),
                "expected_recovered_mass_kg": round(float(recovered_mass_samples.mean()), 2),
                "linear_baseline_p50_kgco2e": round(float(np.median(linear_kgco2e)), 2),
                "circular_net_kgco2e": {
                    "p10": round(float(net_p10), 2),
                    "p50": round(float(net_p50), 2),
                    "p90": round(float(net_p90), 2),
                },
                "avoided_carbon_kgco2e": {
                    "p10": round(float(p10), 2),
                    "p50": round(float(p50), 2),
                    "p90": round(float(p90), 2),
                },
            }
        )

    line_reports.sort(key=lambda r: r["avoided_carbon_kgco2e"]["p50"], reverse=True)

    lin_p50 = float(np.median(total_linear_draws))
    circ_p10, circ_p50, circ_p90 = np.percentile(total_circular_draws, [10, 50, 90])
    av_p10, av_p50, av_p90 = np.percentile(total_avoided_draws, [10, 50, 90])
    reduction_pct = (av_p50 / lin_p50 * 100.0) if lin_p50 > 0 else 0.0

    return {
        "summary": {
            "line_items": len(items),
            "monte_carlo_draws": monte_carlo_draws,
            "total_mass_kg": round(total_mass_kg, 2),
            "expected_diverted_mass_kg": round(diverted_mass_expected_kg, 2),
            "mass_circularity_pct": round((diverted_mass_expected_kg / total_mass_kg) * 100.0, 2),
            "linear_baseline_p50_kgco2e": round(lin_p50, 2),
            "circular_net_kgco2e": {
                "p10": round(float(circ_p10), 2),
                "p50": round(float(circ_p50), 2),
                "p90": round(float(circ_p90), 2),
            },
            "avoided_carbon_kgco2e": {
                "p10": round(float(av_p10), 2),
                "p50": round(float(av_p50), 2),
                "p90": round(float(av_p90), 2),
            },
            "median_carbon_reduction_pct": round(reduction_pct, 2),
        },
        "hotspots_by_avoided_carbon": line_reports,
    }
