"""
Proxy para consultar contratos del SECOP II / datos.gov.co

Permite buscar contratos de prestación de servicios por contratación directa
en el repositorio abierto del Estado colombiano, sin exponer la URL externa
directamente al cliente.

Dataset: SECOP II - Contratos Electrónicos
URL: https://www.datos.gov.co/resource/jbjy-vk9h.json
"""
import urllib.parse
import urllib.request
import json
import logging

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

logger = logging.getLogger(__name__)

# Dataset público SECOP II en datos.gov.co (Socrata)
SECOP_II_API_URL = "https://www.datos.gov.co/resource/jbjy-vk9h.json"

# Campos del dataset que nos interesan para mostrar en búsqueda
CAMPOS_SELECCIONADOS = (
    "nombre_entidad,nit_entidad,departamento,ciudad,proceso_de_compra,"
    "id_contrato,referencia_del_contrato,estado_contrato,"
    "tipo_de_contrato,modalidad_de_contratacion,justificacion_modalidad_de,"
    "fecha_de_firma,fecha_de_inicio_del_contrato,fecha_de_fin_del_contrato,"
    "proveedor_adjudicado,documento_proveedor,tipodocproveedor,"
    "valor_del_contrato,objeto_del_contrato,duraci_n_del_contrato,"
    "nombre_ordenador_del_gasto,nombre_supervisor,urlproceso"
)

# Filtro base: solo prestación de servicios por contratación directa
FILTRO_BASE = (
    "tipo_de_contrato='Prestación de servicios' "
    "AND modalidad_de_contratacion='Contratación directa'"
)


class SecopConsultaView(APIView):
    """
    Proxy seguro para buscar contratos en SECOP II.

    GET /api/contratacion/secop/consulta/
        Parámetros:
          - q           : texto libre para buscar en objeto_del_contrato
          - departamento: filtro por departamento (ej: "Bogotá", "Antioquia")
          - entidad     : texto libre sobre nombre_entidad
          - anio        : año de firma (ej: 2025)
          - page        : número de página (default 1)
          - page_size   : resultados por página (default 10, max 50)
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # ── Parámetros de entrada ──────────────────────────────────────────
        q = (request.query_params.get('q') or '').strip()
        departamento = (request.query_params.get('departamento') or '').strip()
        entidad = (request.query_params.get('entidad') or '').strip()
        anio = (request.query_params.get('anio') or '').strip()

        try:
            page = max(1, int(request.query_params.get('page', 1)))
            page_size = min(50, max(1, int(request.query_params.get('page_size', 10))))
        except (ValueError, TypeError):
            page = 1
            page_size = 10

        # ── Construir cláusula WHERE ───────────────────────────────────────
        where_parts = [FILTRO_BASE]

        if q:
            # Escapar comillas simples para evitar inyección en SoQL
            q_safe = q.replace("'", "''")
            where_parts.append(
                f"upper(objeto_del_contrato) like upper('%{q_safe}%')"
            )

        if departamento:
            dep_safe = departamento.replace("'", "''")
            where_parts.append(
                f"upper(departamento) like upper('%{dep_safe}%')"
            )

        if entidad:
            ent_safe = entidad.replace("'", "''")
            where_parts.append(
                f"upper(nombre_entidad) like upper('%{ent_safe}%')"
            )

        if anio:
            # Filtrar por año de firma (fecha_de_firma empieza con "YYYY-")
            anio_safe = anio.replace("'", "")[:4]
            if anio_safe.isdigit():
                where_parts.append(
                    f"fecha_de_firma >= '{anio_safe}-01-01T00:00:00' "
                    f"AND fecha_de_firma <= '{anio_safe}-12-31T23:59:59'"
                )

        where_clause = " AND ".join(where_parts)
        offset = (page - 1) * page_size

        # ── Construir petición a la API ────────────────────────────────────
        params = {
            "$select": CAMPOS_SELECCIONADOS,
            "$where": where_clause,
            "$limit": page_size,
            "$offset": offset,
            "$order": "fecha_de_firma DESC",
        }

        # Petición de conteo total (para paginación)
        count_params = {
            "$select": "count(*) as total",
            "$where": where_clause,
        }

        try:
            resultados = self._llamar_api(SECOP_II_API_URL, params)
            conteo_resp = self._llamar_api(SECOP_II_API_URL, count_params)
            total = int(conteo_resp[0].get("total", 0)) if conteo_resp else 0
        except Exception as exc:
            logger.error("Error consultando SECOP II: %s", exc, exc_info=True)
            return Response(
                {"error": "No se pudo conectar con el servicio SECOP. Intente más tarde."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        # ── Normalizar y retornar ──────────────────────────────────────────
        contratos_normalizados = [self._normalizar_contrato(c) for c in resultados]

        return Response({
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, -(-total // page_size)),  # ceil
            "results": contratos_normalizados,
        })

    # ──────────────────────────────────────────────────────────────────────────
    # Métodos internos
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _llamar_api(url: str, params: dict) -> list:
        """
        Realiza una petición GET a la API de Socrata (datos.gov.co).
        Usa urllib para evitar dependencia de requests.
        """
        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"

        req = urllib.request.Request(
            full_url,
            headers={
                "Accept": "application/json",
                "User-Agent": "GESPRECON/1.0 (+https://gesprecon.gov.co)"
            }
        )

        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)

    @staticmethod
    def _normalizar_contrato(raw: dict) -> dict:
        """
        Convierte los nombres de campo del dataset de SECOP II al formato
        camelCase que espera el frontend.
        """
        url_proceso = raw.get("urlproceso", {})
        if isinstance(url_proceso, dict):
            url_proceso = url_proceso.get("url", "")

        return {
            "nombreEntidad": raw.get("nombre_entidad", ""),
            "nitEntidad": raw.get("nit_entidad", ""),
            "departamento": raw.get("departamento", ""),
            "ciudad": raw.get("ciudad", ""),
            "procesoDeCompra": raw.get("proceso_de_compra", ""),
            "idContrato": raw.get("id_contrato", ""),
            "referenciaContrato": raw.get("referencia_del_contrato", ""),
            "estadoContrato": raw.get("estado_contrato", ""),
            "tipoContrato": raw.get("tipo_de_contrato", ""),
            "modalidadContratacion": raw.get("modalidad_de_contratacion", ""),
            "justificacionModalidad": raw.get("justificacion_modalidad_de", ""),
            "fechaDeFirma": raw.get("fecha_de_firma", ""),
            "fechaInicio": raw.get("fecha_de_inicio_del_contrato", ""),
            "fechaFin": raw.get("fecha_de_fin_del_contrato", ""),
            "proveedorAdjudicado": raw.get("proveedor_adjudicado", ""),
            "documentoProveedor": raw.get("documento_proveedor", ""),
            "tipoDocProveedor": raw.get("tipodocproveedor", ""),
            "valorContrato": raw.get("valor_del_contrato", "0"),
            "objetoContrato": raw.get("objeto_del_contrato", ""),
            "duracionContrato": raw.get("duraci_n_del_contrato", ""),
            "ordenadorGasto": raw.get("nombre_ordenador_del_gasto", ""),
            "supervisor": raw.get("nombre_supervisor", ""),
            "urlProceso": url_proceso,
        }
