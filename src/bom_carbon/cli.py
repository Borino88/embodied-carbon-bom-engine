from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

from src.bom_carbon.engine import BomLineInput, assess_bom


def load_bom_csv(path: Path) -> list[BomLineInput]:
    items: list[BomLineInput] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            yield_raw = (row.get("expected_recovery_yield") or "").strip()
            unc_raw = (row.get("condition_uncertainty") or "").strip()
            items.append(
                BomLineInput(
                    element_id=row["element_id"].strip(),
                    material_id=row["material_id"].strip(),
                    mass_kg=float(row["mass_kg"]),
                    pathway=(row.get("pathway") or "direct_reuse").strip(),
                    expected_recovery_yield=float(yield_raw) if yield_raw else None,
                    condition_uncertainty=float(unc_raw) if unc_raw else 0.08,
                )
            )
    return items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bom-carbon",
        description="Pre-demolition Bill-of-Materials embodied carbon & salvage uncertainty CLI.",
    )
    parser.add_argument("--input", required=True, help="Path to structural BoM CSV file")
    parser.add_argument("--draws", type=int, default=2000, help="Monte Carlo draws (default: 2000)")
    parser.add_argument("--seed", type=int, default=42, help="PRNG seed (default: 42)")
    parser.add_argument("--json-out", default=None, help="Optional output path for full JSON report")
    args = parser.parse_args(argv)

    try:
        items = load_bom_csv(Path(args.input))
        report = assess_bom(items, monte_carlo_draws=args.draws, seed=args.seed)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    s = report["summary"]
    av = s["avoided_carbon_kgco2e"]
    print(
        f"Assessed {s['line_items']} structural elements | Mass: {s['total_mass_kg']:,.1f} kg | "
        f"Circularity: {s['mass_circularity_pct']:.1f}%"
    )
    print(
        f"Linear Baseline (p50): {s['linear_baseline_p50_kgco2e']:,.1f} kgCO2e | "
        f"Avoided Carbon (p10 / p50 / p90): {av['p10']:,.1f} / {av['p50']:,.1f} / {av['p90']:,.1f} kgCO2e "
        f"({s['median_carbon_reduction_pct']:.1f}% reduction)"
    )

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Saved JSON report to {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
