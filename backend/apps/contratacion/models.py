"""
Archivo de modelos principal para la app de contratación
Importa modelos desde la capa de infraestructura para compatibilidad con Django
"""

# Importar modelos desde la capa de infraestructura
from .infrastructure.models import (
    ProcesoContratacionModel,
    ContratoModel,
    GarantiaModel,
    ModificacionContratoModel,
    EstudioPrevioModel,
    DocumentoContractualModel,
    SupervisionModel,
    LiquidacionModel,
    MatrizDocumentosRequeridosModel,
    ChecklistProcesoContratacionModel,
)

# Exportar para que Django los detecte
__all__ = [
    'ProcesoContratacionModel',
    'ContratoModel',
    'GarantiaModel',
    'ModificacionContratoModel',
    'EstudioPrevioModel',
    'DocumentoContractualModel',
    'SupervisionModel',
    'LiquidacionModel',
    'MatrizDocumentosRequeridosModel',
    'ChecklistProcesoContratacionModel',
]
