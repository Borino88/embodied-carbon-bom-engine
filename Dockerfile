# ==============================================================================
# Stage 1: Wheel Builder
# ==============================================================================
FROM python:3.11-slim-bookworm AS builder

WORKDIR /build

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip wheel --no-cache-dir --wheel-dir /build/wheels -r requirements.txt

# ==============================================================================
# Stage 2: Hardened Non-Root Production Runtime
# ==============================================================================
FROM python:3.11-slim-bookworm AS runtime

LABEL org.opencontainers.image.title="Embodied Carbon & Circular BoM Assessment Engine"
LABEL org.opencontainers.image.description="Pre-demolition structural Bill-of-Materials lifecycle carbon (A1-A3, C1-C4, Module D) and Monte Carlo salvage uncertainty microservice & CLI."
LABEL org.opencontainers.image.source="https://github.com/Borino88/embodied-carbon-bom-engine"
LABEL org.opencontainers.image.url="https://fattahi.xyz"
LABEL org.opencontainers.image.documentation="https://github.com/Borino88/embodied-carbon-bom-engine#readme"
LABEL org.opencontainers.image.version="1.0.0"
LABEL org.opencontainers.image.licenses="MIT"
LABEL org.opencontainers.image.authors="Mahdi Fattahi <a.borino88@gmail.com>"

RUN groupadd -g 1000 appgroup \
    && useradd -u 1000 -g appgroup -s /bin/bash -m appuser

WORKDIR /app

COPY --from=builder /build/wheels /tmp/wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/tmp/wheels -r requirements.txt \
    && rm -rf /tmp/wheels

COPY src/ ./src/
COPY data/ ./data/

RUN chown -R appuser:appgroup /app

USER appuser

ENV PYTHONPATH=/app

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health').read()" || exit 1

EXPOSE 8000

CMD ["uvicorn", "src.bom_carbon.api:app", "--host", "0.0.0.0", "--port", "8000"]
