#!/usr/bin/env bash
# ==============================================================================
# rollback.sh — Revierte una SPA F-Frontend a una versión anterior.
#
# Uso:
#   ./docker/scripts/rollback.sh \
#       --service nomina-ui \
#       --to v2.3.1 \
#       --reason "p1-bug-aprobacion-periodo"
#
# Requiere:
#   - docker y docker compose instalados
#   - Acceso a GHCR (docker login ghcr.io/gesprecon si la imagen no está en caché)
#   - COMPOSE_FILE apunta al stack con docker-compose.ui.yml
#
# Tiempo objetivo: < 5 min desde decisión a versión anterior operativa (§18.4).
# Referencia: docs/F_FRONTEND_ARQUITECTURA.md §18 Plan de rollback
# ==============================================================================
set -euo pipefail

# ── Colores ────────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

# ── Argumentos ────────────────────────────────────────────────────────────────
SERVICE=""
TO_VERSION=""
REASON=""

usage() {
  echo "Uso: $0 --service <nombre> --to <version> --reason <motivo>"
  echo ""
  echo "  --service   Nombre del servicio Docker (ej: nomina-ui, presupuesto-ui)"
  echo "  --to        Tag de imagen a restaurar   (ej: v2.3.1)"
  echo "  --reason    Motivo del rollback (se registra en el log)"
  echo ""
  echo "Servicios válidos: comercial-ui | presupuesto-ui | nomina-ui | contabilidad-ui | dian-ui"
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --service) SERVICE="$2"; shift 2;;
    --to)      TO_VERSION="$2"; shift 2;;
    --reason)  REASON="$2"; shift 2;;
    -h|--help) usage;;
    *) echo -e "${RED}Argumento desconocido: $1${NC}"; usage;;
  esac
done

[[ -z "$SERVICE" || -z "$TO_VERSION" || -z "$REASON" ]] && {
  echo -e "${RED}Faltan argumentos obligatorios.${NC}"; usage
}

VALID_SERVICES=("comercial-ui" "presupuesto-ui" "nomina-ui" "contabilidad-ui" "dian-ui")
[[ " ${VALID_SERVICES[*]} " =~ " ${SERVICE} " ]] || {
  echo -e "${RED}Servicio '${SERVICE}' no reconocido.${NC}"; usage
}

# ── Config ─────────────────────────────────────────────────────────────────────
GHCR_REPO="ghcr.io/gesprecon"
COMPOSE_FILES="-f docker-compose.yml -f docker-compose.ui.yml"
POSTMORTEM_DIR="docs/postmortems"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
ACTOR="${USER:-unknown}"
IMAGE="${GHCR_REPO}/${SERVICE}:${TO_VERSION}"

# ── Directorio raíz del proyecto ──────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${PROJECT_ROOT}"

echo ""
echo -e "${YELLOW}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${YELLOW}║  ROLLBACK F-Frontend — ${SERVICE} → ${TO_VERSION}${NC}"
echo -e "${YELLOW}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "  Actor:    ${ACTOR}"
echo -e "  Servicio: ${SERVICE}"
echo -e "  Versión:  ${TO_VERSION}"
echo -e "  Motivo:   ${REASON}"
echo -e "  Hora:     ${TIMESTAMP}"
echo ""

# ── Paso 1: verificar que la imagen existe en GHCR ────────────────────────────
echo -e "${YELLOW}[1/5] Verificando imagen ${IMAGE} en GHCR...${NC}"
if ! docker pull "${IMAGE}" &>/dev/null; then
  echo -e "${RED}ERROR: La imagen ${IMAGE} no existe o no es accesible en GHCR.${NC}"
  echo "  → Ejecuta 'docker login ghcr.io' e intenta de nuevo."
  exit 1
fi
echo -e "${GREEN}  ✓ Imagen disponible.${NC}"

# ── Paso 2: actualizar el service en docker-compose.ui.yml ──────────────────
# Usamos docker compose con sobreescritura del image via variable de entorno.
# La imagen se sobreescribe en tiempo de runtime con DOCKER_IMAGE_<SVC>.
# Alternativamente: editar docker-compose.ui.yml inline (ver nota abajo).
echo -e "${YELLOW}[2/5] Cambiando imagen de ${SERVICE} a ${TO_VERSION}...${NC}"

ENV_VAR_NAME="DOCKER_IMAGE_$(echo "${SERVICE}" | tr '[:lower:]-' '[:upper:]_')"
export "${ENV_VAR_NAME}=${IMAGE}"
# Nota: si docker-compose.ui.yml usa build: context en lugar de image:, se
# necesita un override. En rollback usamos la imagen preconstruida directamente.

# ── Paso 3: desplegar la versión anterior (in-place) ─────────────────────────
echo -e "${YELLOW}[3/5] Desplegando ${SERVICE}:${TO_VERSION} (in-place, sin downtime)...${NC}"
DOCKER_DEFAULT_PLATFORM="linux/amd64" \
  docker compose ${COMPOSE_FILES} up -d --no-deps \
    --pull never \
    --force-recreate \
    "${SERVICE}" 2>&1 | tail -20
echo -e "${GREEN}  ✓ Contenedor reemplazado.${NC}"

# ── Paso 4: validar health ──────────────────────────────────────────────────
echo -e "${YELLOW}[4/5] Validando health check de ${SERVICE}...${NC}"
CONTAINER_NAME="gesprecon_$(echo "${SERVICE}" | tr '-' '_')"
MAX_RETRIES=18  # 18 × 5s = 90 s de espera máxima
for i in $(seq 1 "${MAX_RETRIES}"); do
  STATUS=$(docker inspect --format='{{.State.Health.Status}}' "${CONTAINER_NAME}" 2>/dev/null || echo "missing")
  if [[ "${STATUS}" == "healthy" ]]; then
    echo -e "${GREEN}  ✓ Health OK (${STATUS}).${NC}"
    break
  fi
  if [[ "$i" -eq "${MAX_RETRIES}" ]]; then
    echo -e "${RED}  ✗ Health check no pasó tras $(( MAX_RETRIES * 5 )) s. Estado: ${STATUS}${NC}"
    echo "    Revisar logs: docker logs ${CONTAINER_NAME} --tail 50"
    exit 1
  fi
  echo "    ($i/${MAX_RETRIES}) Estado: ${STATUS} — esperando 5 s..."
  sleep 5
done

# ── Paso 5: notificación y draft de postmortem ──────────────────────────────
echo -e "${YELLOW}[5/5] Creando draft de postmortem...${NC}"
mkdir -p "${POSTMORTEM_DIR}"
POSTMORTEM_DATE=$(date -u +"%Y-%m-%d")
POSTMORTEM_FILE="${POSTMORTEM_DIR}/${POSTMORTEM_DATE}-${SERVICE}-rollback.md"

if [[ ! -f "${POSTMORTEM_FILE}" ]]; then
cat > "${POSTMORTEM_FILE}" <<POSTMORTEM_EOF
# Postmortem — Rollback ${SERVICE} ${TO_VERSION}

> **Estado:** borrador (completar en < 24 h, §18.13)
> **Deadline postmortem final:** ${POSTMORTEM_DATE} + 72 h
> **Referencia:** docs/F_FRONTEND_ARQUITECTURA.md §18

## Resumen
- **Qué:** rollback de ${SERVICE} a versión ${TO_VERSION}
- **Cuándo:** ${TIMESTAMP}
- **Motivo declarado:** ${REASON}
- **Ejecutado por:** ${ACTOR}

## Línea de tiempo
| Hora (UTC) | Evento |
|------------|--------|
| ${TIMESTAMP} | Rollback iniciado por ${ACTOR} vía rollback.sh |
| … | Completar con horas exactas |

## Causa raíz
> Completar: análisis 5 whys + commit que introdujo el bug.

## Impacto
> Completar: usuarios afectados, duración, datos comprometidos (si los hay).

## Detección
> Completar: cómo se detectó (auto-rollback, reporte usuario, monitoreo).

## Mitigación
- Rollback a ${TO_VERSION} aplicado con \`rollback.sh\`
- Tiempo de retorno a verde: …

## Acciones (completar antes de re-desplegar la versión afectada)
- [ ] Identificar commit que introdujo el bug
- [ ] Agregar test de regresión que reproduzca el bug
- [ ] Verificar que el fix está incluido en el siguiente release
- [ ] Actualizar CHANGELOG con entrada en \`### Failed releases\`
- [ ] Revisar umbrales de métricas si el bug no fue detectado antes del canary

## Lecciones
> Completar tras la revisión.
POSTMORTEM_EOF
  echo -e "${GREEN}  ✓ Draft creado en ${POSTMORTEM_FILE}${NC}"
else
  echo -e "  ℹ Draft ya existe en ${POSTMORTEM_FILE}"
fi

# ── Resumen final ──────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ROLLBACK COMPLETADO ✓                                   ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "  Servicio activo:  ${SERVICE}:${TO_VERSION}"
echo -e "  Postmortem draft: ${POSTMORTEM_FILE}"
echo ""
echo -e "${YELLOW}Próximos pasos (§18.13):${NC}"
echo "  1. Notificar en #incidents: motivo + versión + tiempo de resolución"
echo "  2. Completar el postmortem en < 24 h"
echo "  3. Revisar causa raíz ANTES de re-intentar desplegar la versión afectada"
echo ""
