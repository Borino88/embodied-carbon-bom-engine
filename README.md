# Embodied Carbon & Circular BoM Assessment Engine

[![CI & Docker Multi-Arch Publish](https://github.com/Borino88/embodied-carbon-bom-engine/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/Borino88/embodied-carbon-bom-engine/actions/workflows/docker-publish.yml)
[![Docker Hub](https://img.shields.io/badge/Docker%20Hub-borino88%2Fembodied--carbon--bom--engine-2496ED?logo=docker&logoColor=white)](https://hub.docker.com/r/borino88/embodied-carbon-bom-engine)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

Containerized Python microservice (FastAPI) and CLI for evaluating pre-demolition structural Bills of Materials (BoMs) across lifecycle carbon stages ($A1\text{–}A3$ virgin production, $C1\text{–}C4$ deconstruction/disposal, and Module $D$ circular recovery credits) with vectorized Monte Carlo uncertainty bounds (`p10`, `p50`, `p90`).

## Why Uncertainty Bounds Matter in Pre-Demolition Audits

Deterministic carbon calculators multiply a single mass figure by a static emission factor and assume 100% recovery yield. In field pre-demolition audits:
- Mill and kiln energy mixes introduce 11%–16% dispersion on virgin $A1\text{–}A3$ intensities.
- Physical recovery yields during selective deconstruction vary significantly based on connection types (bolted vs. welded steel, mortar strength on facing brick, glazing seal condition).

`embodied-carbon-bom-engine` propagates both sources of uncertainty across `2,000` seeded Monte Carlo draws per assessment, ranking structural elements by median avoided carbon (`kgCO2e`) while surfacing conservative `p10` downside bounds for circular procurement decisions.

---

## Docker Quick-Start (`linux/amd64`, `linux/arm64`)

Built as a hardened two-stage image running under an unprivileged non-root UID (`1000`) with OCI metadata and `/health` probes.

```bash
docker pull borino88/embodied-carbon-bom-engine:latest

# 1. Run as a REST API microservice on port 8000
docker run --rm -p 8000:8000 borino88/embodied-carbon-bom-engine:latest

# 2. Or execute batch CLI assessment against a mounted CSV schedule
docker run --rm \
  -v "${PWD}/data:/workspace:ro" \
  borino88/embodied-carbon-bom-engine:latest \
  python -m src.bom_carbon.cli --input /workspace/sample_warehouse_bom.csv
```

---

## REST API Usage

### `POST /v1/assess`

```bash
curl -X POST http://localhost:8000/v1/assess \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "WAREHOUSE-NORTH-04",
    "monte_carlo_draws": 2000,
    "seed": 42,
    "items": [
      {
        "element_id": "PORTAL-FRAME-S355",
        "material_id": "structural_steel_s355",
        "mass_kg": 28400,
        "pathway": "direct_reuse",
        "expected_recovery_yield": 0.88,
        "condition_uncertainty": 0.06
      },
      {
        "element_id": "CURTAINWALL-ALU",
        "material_id": "aluminum_extrusion_6063",
        "mass_kg": 3100,
        "pathway": "closed_loop_recycling"
      }
    ]
  }'
```

### Supported End-of-Life Pathways
- `direct_reuse` — Selective dismantling, cleaning/testing, and structural re-certification (displaces virgin $A1\text{–}A3$ minus minor reconditioning).
- `closed_loop_recycling` — Scrap remelting/reprocessing (e.g., EAF steel, secondary aluminum/copper) applying material-specific virgin substitution ratios.
- `downcycling` — Crushing into low-grade aggregate fill (displaces aggregate rather than primary binder/metal).
- `landfill` — Linear baseline ($C1\text{–}C4$ demolition + disposal burden, zero Module $D$ credit).

---

## Local Development & Verification

```bash
pip install -r requirements.txt
pip install pytest httpx

# Run unit & API tests
PYTHONPATH=. pytest -v

# Run CLI against included 8-element warehouse BoM
PYTHONPATH=. python -m src.bom_carbon.cli --input data/sample_warehouse_bom.csv
```

## License

MIT
