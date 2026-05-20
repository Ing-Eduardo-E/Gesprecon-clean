# syntax=docker/dockerfile:1.7
###############################################################################
# Dockerfile contabilidad-service — F3.5
#
# docker build -f services/contabilidad-service/Dockerfile -t contabilidad-service:latest .
###############################################################################

############################
# Stage 1 — builder
############################
FROM python:3.11-slim AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /build

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        build-essential libpq-dev libffi-dev curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
 && mv /root/.local/bin/uv /usr/local/bin/uv

COPY pyproject.toml uv.lock README.md ./
COPY services/core-platform/pyproject.toml         ./services/core-platform/pyproject.toml
COPY services/iam-service/pyproject.toml            ./services/iam-service/pyproject.toml
COPY services/presupuesto-service/pyproject.toml    ./services/presupuesto-service/pyproject.toml
COPY services/procurement-service/pyproject.toml    ./services/procurement-service/pyproject.toml
COPY services/contabilidad-service/pyproject.toml   ./services/contabilidad-service/pyproject.toml
COPY shared/gesprecon_commons/pyproject.toml        ./shared/gesprecon_commons/pyproject.toml

RUN uv sync --frozen --no-dev --package contabilidad-service --no-install-project

COPY shared/gesprecon_commons      ./shared/gesprecon_commons
COPY services/contabilidad-service ./services/contabilidad-service
RUN uv sync --frozen --no-dev --package contabilidad-service


############################
# Stage 2 — runtime
############################
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=contabilidad_service.settings.prod \
    PORT=8000

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        libpq5 libffi8 curl ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 1000 app \
 && useradd  --system --uid 1000 --gid app --home-dir /app --shell /sbin/nologin app

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app services/contabilidad-service /app

USER app
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/healthz/ || exit 1

CMD ["gunicorn", "contabilidad_service.asgi:application", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", "--timeout", "60", \
     "--access-logfile", "-", "--error-logfile", "-"]
