"""
Modelos de infraestructura del módulo presupuestal

NOTA 2025-11-27: Implementación del módulo CDP (Disponibilidades Presupuestales)
NOTA 2025-11-27: Implementación del módulo RP (Registros Presupuestales)
"""
from .catalogos_presupuestales import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)
from .catalogos_contables import CatalogoContable, TipoEntidadContable, CatalogoContraloria, TipoPresupuestoContraloria
from .rubro import RubroPresupuestal
from .aprobacion_presupuestal import AprobacionPresupuestalInicial
from .solicitud_modificacion_model import SolicitudModificacionPresupuestal
from .detalle_modificacion_model import DetalleModificacionPresupuestal
from .acto_administrativo_model import ActoAdministrativo
from .ingresos import (
    IngresoProyectado,
    IngresoReconocido,
    ModificacionReconocimiento,
    IngresoRecaudado,
    DocumentoRecaudoPorClasificar,
    ClasificacionDRXC,
    EstadoDRXC,
    OrigenRecaudo,
    ReintegroIngreso,
    EstadoReintegro,
    MotivoReintegro,
)
from .cdp import (
    CertificadoDisponibilidadPresupuestal,
    CDPDetalle,
)
from .rp import (
    RegistroPresupuestal,
    EstadoRP,
    TipoContratoRP,
    ModalidadSeleccionRP,
    RPDetalleCDP,
    RPDetalleRubro,
    CronogramaPago,
    EstadoCronograma,
)
from .op.op_model import ObligacionPresupuestal, EstadoOP
from .op.op_detalle_rubro_model import OPDetalleRubro
from .pagos.pago_model import PagoPresupuestal, EstadoPP, MedioPago
from .pagos.pp_detalle_rubro_model import PPDetalleRubro
from .pagos.pac_model import ProgramaAnualCaja, FuenteFinanciacionPAC
from .pagos_no_presupuestales import DeduccionPresupuestal, OrdenPagoNoPresupuestal
from .responsable_documento import (
    ResponsableDocumento,
    TipoResponsable,
    RolEnDocumento,
)
from .reservas import (
    ReservaPresupuestal,
    MovimientoReserva,
    TipoReserva,
    EstadoReserva,
    TipoGastoReserva,
)
from .vigencias_futuras import (
    AutorizacionVigenciaFutura,
    DetalleVigenciaFutura,
)
from .eice import (
    DisponibilidadCajaEICE,
    ExcedenteFinancieroEICE,
    DistribucionExcedente,
    TipoDistribucion,
    EstadoExcedente,
    GastoOperacionComercialEICE,
    CategoriaGastoComercial,
)


__all__ = [
    # Catálogos
    'CatalogoCCPETIngresos',
    'CatalogoCCPETGastos',
    'CatalogoEICEIngresos',
    'CatalogoEICEGastos',
    'CatalogoContable',
    'TipoEntidadContable',
    'CatalogoContraloria',
    'TipoPresupuestoContraloria',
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
    'ModificacionReconocimiento',
    'IngresoRecaudado',
    'DocumentoRecaudoPorClasificar',
    'ClasificacionDRXC',
    'EstadoDRXC',
    'OrigenRecaudo',
    'ReintegroIngreso',
    'EstadoReintegro',
    'MotivoReintegro',
    # CDP (Disponibilidades Presupuestales)
    'CertificadoDisponibilidadPresupuestal',
    'CDPDetalle',
    # RP (Registros Presupuestales)
    'RegistroPresupuestal',
    'EstadoRP',
    'TipoContratoRP',
    'ModalidadSeleccionRP',
    'RPDetalleCDP',
    'RPDetalleRubro',
    'CronogramaPago',
    'EstadoCronograma',
    # OP (Obligaciones Presupuestales)
    'ObligacionPresupuestal',
    'OPDetalleRubro',
    'EstadoOP',
    # Pagos (Pagos Presupuestales)
    'PagoPresupuestal',
    'PPDetalleRubro',
    'EstadoPP',
    'MedioPago',
    # Pagos No Presupuestales (Deducciones y Retenciones)
    'DeduccionPresupuestal',
    'OrdenPagoNoPresupuestal',
    # PAC (Programa Anual Mensualizado de Caja)
    'ProgramaAnualCaja',
    'FuenteFinanciacionPAC',
    # Responsables de Documentos
    'ResponsableDocumento',
    'TipoResponsable',
    'RolEnDocumento',
    # EICE (Empresas Industriales y Comerciales del Estado)
    'DisponibilidadCajaEICE',
    'ExcedenteFinancieroEICE',
    'DistribucionExcedente',
    'TipoDistribucion',
    'EstadoExcedente',
    'GastoOperacionComercialEICE',
    'CategoriaGastoComercial',
    # Vigencias Futuras (Ley 819/2003)
    'AutorizacionVigenciaFutura',
    'DetalleVigenciaFutura',
]
