# syntax=docker/dockerfile:1.7
###############################################################################
# Dockerfile iam-service — F2.2 B9
#
# Imagen real de producción: Django ASGI + gunicorn (UvicornWorker).
#
# IMPORTANTE: Build context = raíz del monorepo (NO services/iam-service).
#   docker build -f services/iam-service/Dockerfile -t iam-service:latest .
#
# Esto permite resolver la dependencia workspace `gesprecon-commons`
# (uv.lock vive en la raíz junto al pyproject.toml del workspace).
###############################################################################

############################
# Stage 1 — builder (uv)
############################
FROM python:3.11-slim AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /build

# Toolchain mínima para psycopg2-binary, cryptography, argon2-cffi.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        build-essential libpq-dev libffi-dev curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Instalar uv (binario standalone).
RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
 && mv /root/.local/bin/uv /usr/local/bin/uv

# Manifiestos del workspace (cache de capa para deps).
COPY pyproject.toml uv.lock README.md ./
COPY services/core-platform/pyproject.toml ./services/core-platform/pyproject.toml
COPY services/iam-service/pyproject.toml ./services/iam-service/pyproject.toml
COPY shared/gesprecon_commons/pyproject.toml ./shared/gesprecon_commons/pyproject.toml

# Sync solo dependencias (sin código aún) — capa cacheable.
RUN uv sync --frozen --no-dev --package iam-service --no-install-project

# Ahora copia el código y termina el sync (instala el propio paquete).
COPY shared/gesprecon_commons ./shared/gesprecon_commons
COPY services/iam-service ./services/iam-service
RUN uv sync --frozen --no-dev --package iam-service


############################
# Stage 2 — runtime
############################
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=iam_service.settings.prod \
    PORT=8000

# Solo runtime libs (no toolchain).
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        libpq5 libffi8 curl ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 1000 app \
 && useradd  --system --uid 1000 --gid app --home-dir /app --shell /sbin/nologin app

WORKDIR /app

# Virtualenv ya resuelta con todas las deps + gesprecon-commons + iam-service.
COPY --from=builder /opt/venv /opt/venv

# Código del servicio.
COPY --chown=app:app services/iam-service /app

USER app

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/healthz/ || exit 1

# gunicorn + UvicornWorker (ASGI) — 3 workers, timeout 60s.
CMD ["gunicorn", "iam_service.asgi:application", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
