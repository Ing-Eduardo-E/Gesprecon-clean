"""
Modelos para Reportes Contables ante plataformas de control
CHIP (ICPC, BDME, ECIC), SIA Contralorías, SUI, Publicación Web

Cada modelo define el mapeo exacto entre:
  - Campos internos de Gesprecon (tablas existentes)
  - Campos requeridos por cada plataforma (archivos planos CSV/TXT/XBRL)
"""

from .centro_servicio_model import CentroServicio, TipoServicioPublico
from .entidad_reciproca_model import (
    EntidadPublicaCGN,
    ReglaEliminacionReciproca,
    OperacionReciproca,
)
from .bdme_model import (
    EstadoDeudaBDME,
    CondicionDeudor,
    NaturalezaDeudor,
    TipoIdentificacion,
    DeudorMorosoBDME,
    AcuerdoPagoBDME,
)
from .ecic_model import (
    CategoriaECIC,
    OpcionRespuestaECIC,
    PreguntaECIC,
    EvaluacionECIC,
    RespuestaECIC,
)
from .reporte_generado_model import (
    PlataformaReporte,
    CategoriaReporte,
    EstadoReporteGenerado,
    ReporteGenerado,
    CalendarioReportes,
)
from .cambios_relevantes_model import (
    CambioRelevanteCGN,
    TipoCambio,
    ImpactoCambio,
)
