# =============================================================================
# GESPRECON - Dockerfile para Railway
# Sistema de Gestión Presupuestal y Contable
# Backend Django + Frontend React (servido por WhiteNoise)
# Última actualización: 2026-03-17 - Seguridad: usuario no-root, librerías sistema completas, SECRET_KEY fuera de imagen
# =============================================================================

# ---- Etapa 1: Build del Frontend ----
FROM node:22-alpine AS frontend-builder

# Instalar pnpm via corepack
RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /frontend

# Copiar archivos de dependencias (package.json + pnpm-lock.yaml)
COPY frontend/package.json frontend/pnpm-lock.yaml ./

# Instalar dependencias (pnpm respeta el lockfile estrictamente)
RUN pnpm install --frozen-lockfile

# Copiar código fuente del frontend
COPY frontend/ ./

# Construir para producción
# La URL del API se configurará en Railway
ARG VITE_API_URL
ENV VITE_API_URL=${VITE_API_URL:-https://api.gesprecon.com}
ENV NODE_ENV=production

# Build con más información de debug en caso de error
RUN pnpm run build || { echo "Build failed. Verificando dependencias..."; pnpm list; exit 1; }

# ---- Etapa 2: Backend Python ----
FROM python:3.13-slim

# Variables de entorno
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV DJANGO_SETTINGS_MODULE=config.settings
# Variables por defecto para el build (SECRET_KEY y credenciales se configuran SOLO en Railway)
ENV DEBUG=False
ENV ALLOWED_HOSTS=*

# Directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    # PostgreSQL
    postgresql-client \
    libpq-dev \
    # Compilación C/C++
    build-essential \
    gcc \
    # Cryptography, bcrypt, cffi
    libssl-dev \
    libffi-dev \
    # XML (lxml, signxml DIAN)
    libxml2-dev \
    libxslt1-dev \
    libxmlsec1-dev \
    # Imágenes (Pillow, reportlab)
    libjpeg-dev \
    libpng-dev \
    libfreetype6-dev \
    zlib1g-dev \
    # PDF (weasyprint)
    libpango-1.0-0 \
    libcairo2 \
    fonts-dejavu \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependencias Python
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar archivos específicos del proyecto backend (evitar copias duplicadas)
COPY backend/manage.py .
COPY backend/fix_migration_history.py .
COPY backend/config ./config
COPY backend/apps ./apps
COPY backend/templates ./templates
COPY backend/data ./data
COPY backend/fix_migrations.py .

# Copiar el frontend compilado al directorio static de Django
COPY --from=frontend-builder /frontend/dist /app/static/frontend

# Crear directorios necesarios y usuario no-root (seguridad)
RUN mkdir -p /app/staticfiles /app/media && \
    useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Puerto (Railway lo asigna automáticamente)
EXPOSE 8000

# Health check para Railway/Docker
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:${PORT:-8000}/health/'); print('ok')" || exit 1

# Comando de inicio
CMD ["sh", "-c", "\
    echo '=== Iniciando Gesprecon ===' && \
    echo 'DJANGO_SETTINGS_MODULE:' $DJANGO_SETTINGS_MODULE && \
    echo 'PYTHONPATH:' $PYTHONPATH && \
    echo 'Verificando estructura...' && ls -la /app/ && \
    echo 'Recolectando archivos estáticos...' && \
    python manage.py collectstatic --noinput && \
    echo 'Corrigiendo historial de migraciones...' && \
    python fix_migration_history.py || true && \
    echo 'Ejecutando migraciones...' && \
    python manage.py migrate --noinput && \
    echo 'Configurando datos iniciales...' && \
    python manage.py setup_initial_data && \
    echo 'Iniciando servidor Gunicorn...' && \
    gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 2 --timeout 120 --access-logfile - --error-logfile -"]

