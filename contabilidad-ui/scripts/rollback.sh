#!/usr/bin/env bash
# rollback.sh — revierte contabilidad-ui a un tag anterior de imagen Docker
# Uso: ./scripts/rollback.sh <tag-anterior>
# Ejemplo: ./scripts/rollback.sh 2026-05-15-abc1234
set -euo pipefail

PREV_TAG="${1:-}"

if [[ -z "$PREV_TAG" ]]; then
  echo "❌ Error: se requiere el tag anterior como argumento."
  echo "   Uso: ./scripts/rollback.sh <tag-anterior>"
  echo ""
  echo "   Tags disponibles en el registro local:"
  docker images gesprecon/contabilidad-ui --format "{{.Tag}}" 2>/dev/null || true
  exit 1
fi

echo "⏪ Iniciando rollback de contabilidad-ui a tag: ${PREV_TAG}"

# Verificar que la imagen existe
if ! docker image inspect "gesprecon/contabilidad-ui:${PREV_TAG}" &>/dev/null; then
  echo "❌ La imagen gesprecon/contabilidad-ui:${PREV_TAG} no existe localmente."
  echo "   Intentando pull desde el registro..."
  docker pull "gesprecon/contabilidad-ui:${PREV_TAG}" || {
    echo "❌ No se pudo obtener la imagen. Rollback abortado."
    exit 1
  }
fi

# Ejecutar rollback
TAG="${PREV_TAG}" docker compose up -d --no-build

echo "✅ Rollback completado. contabilidad-ui ejecuta tag: ${PREV_TAG}"
echo ""
echo "   Verificar salud: curl -f http://localhost:5175/health"
