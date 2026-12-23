from __future__ import annotations

from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src import __version__
from src.bom_carbon.catalog import MATERIAL_CATALOG
from src.bom_carbon.engine import BomLineInput, assess_bom

app = FastAPI(
    title="Embodied Carbon & Circular BoM Engine",
    description=(
        "Pre-demolition structural Bill-of-Materials lifecycle carbon (A1-A3, C1-C4, Module D) "
        "and Monte Carlo salvage uncertainty assessment service."
    ),
    version=__version__,
)


class BomItemPayload(BaseModel):
    element_id: str = Field(..., min_length=1, examples=["B2-GIRDER-01"])
    material_id: str = Field(..., examples=["structural_steel_s355"])
    mass_kg: float = Field(..., gt=0, examples=[14500.0])
    pathway: Literal["direct_reuse", "closed_loop_recycling", "downcycling", "landfill"] = "direct_reuse"
    expected_recovery_yield: float | None = Field(default=None, ge=0.0, le=1.0)
    condition_uncertainty: float = Field(default=0.08, ge=0.0, le=0.40)


class AssessmentRequest(BaseModel):
    project_id: str = Field(default="DEMO-SITE-01", min_length=1)
    monte_carlo_draws: int = Field(default=2000, ge=100, le=25000)
    seed: int = Field(default=42)
    items: list[BomItemPayload] = Field(..., min_length=1)


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "healthy",
        "service": "embodied-carbon-bom-engine",
        "version": __version__,
        "materials_loaded": len(MATERIAL_CATALOG),
    }


@app.get("/v1/materials")
def list_materials() -> dict:
    return {
        "count": len(MATERIAL_CATALOG),
        "materials": [m.to_dict() for m in MATERIAL_CATALOG.values()],
    }


@app.post("/v1/assess")
def run_assessment(payload: AssessmentRequest) -> dict:
    try:
        domain_items = [
            BomLineInput(
                element_id=i.element_id,
                material_id=i.material_id,
                mass_kg=i.mass_kg,
                pathway=i.pathway,
                expected_recovery_yield=i.expected_recovery_yield,
                condition_uncertainty=i.condition_uncertainty,
            )
            for i in payload.items
        ]
        result = assess_bom(
            domain_items,
            monte_carlo_draws=payload.monte_carlo_draws,
            seed=payload.seed,
        )
        return {"project_id": payload.project_id, **result}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
