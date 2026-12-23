from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from src.bom_carbon.api import app
from src.bom_carbon.cli import main as cli_main
from src.bom_carbon.engine import BomLineInput, assess_bom

client = TestClient(app)


def test_circular_pathway_carbon_hierarchy_and_quantiles():
    """
    For structural steel sections, avoided carbon must strictly follow:
      direct_reuse > closed_loop_recycling > downcycling > landfill == 0
    and Monte Carlo percentiles must satisfy p10 <= p50 <= p90.
    """
    medians = {}
    for pathway in ("direct_reuse", "closed_loop_recycling", "downcycling", "landfill"):
        res = assess_bom(
            [BomLineInput("COL-01", "structural_steel_s355", 10000.0, pathway=pathway)],
            monte_carlo_draws=2500,
            seed=19,
        )
        av = res["summary"]["avoided_carbon_kgco2e"]
        assert av["p10"] <= av["p50"] <= av["p90"]
        medians[pathway] = av["p50"]

    assert medians["direct_reuse"] > medians["closed_loop_recycling"]
    assert medians["closed_loop_recycling"] > medians["downcycling"]
    assert medians["downcycling"] > medians["landfill"]
    assert medians["landfill"] == pytest.approx(0.0, abs=1e-9)


def test_api_health_materials_and_assessment_endpoints():
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert health.json()["materials_loaded"] >= 8

    mats = client.get("/v1/materials")
    assert mats.status_code == 200
    assert mats.json()["count"] >= 8

    payload = {
        "project_id": "WAREHOUSE-DECON-07",
        "monte_carlo_draws": 1500,
        "seed": 42,
        "items": [
            {
                "element_id": "TRUSS-A1",
                "material_id": "structural_steel_s355",
                "mass_kg": 15000.0,
                "pathway": "direct_reuse",
                "expected_recovery_yield": 0.85,
            },
            {
                "element_id": "MULLION-B2",
                "material_id": "aluminum_extrusion_6063",
                "mass_kg": 2200.0,
                "pathway": "closed_loop_recycling",
            },
        ],
    }
    resp = client.post("/v1/assess", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["project_id"] == "WAREHOUSE-DECON-07"
    assert body["summary"]["total_mass_kg"] == pytest.approx(17200.0)
    assert body["summary"]["median_carbon_reduction_pct"] > 50.0
    assert len(body["hotspots_by_avoided_carbon"]) == 2


def test_api_rejects_unknown_material_and_nonpositive_mass():
    bad_mat = client.post(
        "/v1/assess",
        json={
            "items": [
                {"element_id": "X1", "material_id": "unobtainium_99", "mass_kg": 500.0}
            ]
        },
    )
    assert bad_mat.status_code == 422

    bad_mass = client.post(
        "/v1/assess",
        json={
            "items": [
                {"element_id": "X1", "material_id": "structural_steel_s355", "mass_kg": -10.0}
            ]
        },
    )
    assert bad_mass.status_code == 422


def test_cli_evaluates_sample_warehouse_csv(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    csv_in = repo_root / "data" / "sample_warehouse_bom.csv"
    json_out = tmp_path / "report.json"

    rc = cli_main(["--input", str(csv_in), "--draws", "1000", "--json-out", str(json_out)])
    assert rc == 0
    assert json_out.exists()
