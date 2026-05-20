"""
Archivo de modelos principal para la app presupuestal
Importa modelos desde la capa de infraestructura para compatibilidad con Django

NOTA 2025-11-27: Implementación del módulo CDP (Disponibilidades Presupuestales)
"""

from .infrastructure.models.catalogos_presupuestales import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)
from .infrastructure.models.catalogos_contables import (
    CatalogoContable,
    CatalogoContraloria,
)
from .infrastructure.models.rubro import RubroPresupuestal
from .infrastructure.models.aprobacion_presupuestal import AprobacionPresupuestalInicial
from .infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from .infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
from .infrastructure.models.acto_administrativo_model import ActoAdministrativo
from .infrastructure.models.ingresos import (
    IngresoProyectado,
    IngresoReconocido,
    IngresoRecaudado,
    ModificacionReconocimiento,
    DocumentoRecaudoPorClasificar,
    ClasificacionDRXC,
    ReintegroIngreso,
    EstadoReintegro,
    MotivoReintegro,
)
from .infrastructure.models.cdp import (
    CertificadoDisponibilidadPresupuestal,
    CDPDetalle,
)
from .infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
    CronogramaPago,
)
from .infrastructure.models.op.op_model import ObligacionPresupuestal
from .infrastructure.models.op.op_detalle_rubro_model import OPDetalleRubro
from .infrastructure.models.pagos.pago_model import PagoPresupuestal
from .infrastructure.models.pagos.pp_detalle_rubro_model import PPDetalleRubro
from .infrastructure.models.pagos.pac_model import ProgramaAnualCaja
from .infrastructure.models.pagos_no_presupuestales import (
    DeduccionPresupuestal,
    OrdenPagoNoPresupuestal,
)
from .infrastructure.models.responsable_documento import (
    ResponsableDocumento,
    TipoResponsable,
    RolEnDocumento,
)
from .infrastructure.models.eice import (
    DisponibilidadCajaEICE,
    ExcedenteFinancieroEICE,
    DistribucionExcedente,
    TipoDistribucion,
    EstadoExcedente,
    GastoOperacionComercialEICE,
    CategoriaGastoComercial,
)
from .infrastructure.models.reservas import (
    ReservaPresupuestal,
    MovimientoReserva,
)
from .infrastructure.models.vigencias_futuras import (
    AutorizacionVigenciaFutura,
    DetalleVigenciaFutura,
)

__all__ = [
    # Catálogos
    'CatalogoCCPETIngresos',
    'CatalogoCCPETGastos',
    'CatalogoEICEIngresos',
    'CatalogoEICEGastos',
    'CatalogoContable',
    'CatalogoContraloria',
    # Rubros y Aprobación
    'RubroPresupuestal',
    'AprobacionPresupuestalInicial',
    # Modificaciones Presupuestales
    'SolicitudModificacionPresupuestal',
    'DetalleModificacionPresupuestal',
    'ActoAdministrativo',
    # Ingresos
    'IngresoProyectado',
    'IngresoReconocido',
    'IngresoRecaudado',
    'ModificacionReconocimiento',
    'DocumentoRecaudoPorClasificar',
    'ClasificacionDRXC',
    'ReintegroIngreso',
    'EstadoReintegro',
    'MotivoReintegro',
    # CDP (Disponibilidades Presupuestales)
    'CertificadoDisponibilidadPresupuestal',
    'CDPDetalle',
    # RP (Registros Presupuestales)
    'RegistroPresupuestal',
    'RPDetalleCDP',
    'RPDetalleRubro',
    'CronogramaPago',
    # OP (Obligaciones Presupuestales)
    'ObligacionPresupuestal',
    'OPDetalleRubro',
    # Pagos (Pagos Presupuestales)
    'PagoPresupuestal',
    'PPDetalleRubro',
    'ProgramaAnualCaja',
    # Pagos No Presupuestales (Deducciones/Retenciones)
    'DeduccionPresupuestal',
    'OrdenPagoNoPresupuestal',
    # Reservas Presupuestales
    'ReservaPresupuestal',
    'MovimientoReserva',
    # Vigencias Futuras
    'AutorizacionVigenciaFutura',
    'DetalleVigenciaFutura',
    # Responsables de Documentos
    'ResponsableDocumento',
    'TipoResponsable',
    'RolEnDocumento',
    # EICE
    'DisponibilidadCajaEICE',
    'ExcedenteFinancieroEICE',
    'DistribucionExcedente',
    'TipoDistribucion',
    'EstadoExcedente',
    'GastoOperacionComercialEICE',
    'CategoriaGastoComercial',
]
