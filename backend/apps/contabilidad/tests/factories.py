"""
Fábricas de datos de prueba para el módulo de contabilidad.

Funciones helper para crear entidades de test sin dependencias externas,
siguiendo el patrón establecido en nomina/tests/factories.py.
"""
from __future__ import annotations

from decimal import Decimal
from datetime import date
from typing import Optional, Any

from django.contrib.auth import get_user_model

from apps.comun.models import Empresa, VigenciaFiscal

_User: Any = get_user_model()
User = _User

# Contador de secuencia para evitar colisiones en unique constraints
_SEQ = [300_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


# ---------------------------------------------------------------------------
# Infraestructura: Empresa, Usuario, Vigencia
# ---------------------------------------------------------------------------

def crear_empresa(tipo: str = 'EICE', tag: str = '') -> Empresa:
    """Crea una Empresa válida con NIT único."""
    n = _nxt()
    extra: dict = {}
    if tipo == 'EICE':
        extra['nuid'] = f'NUID-{n}'
    return Empresa.objects.create(
        nombre=f'EmpresaTest {tipo} {tag} {n}',
        nit=f'{n}-1',
        tipo=tipo,
        email=f'empresa{n}@test.co',
        ciudad='Bogota D.C.',
        **extra,
    )


def crear_usuario(empresa: Empresa) -> Any:
    """Crea un Usuario email-based asociado a la empresa."""
    n = _nxt()
    return User.objects.create_user(
        email=f'user{n}@test.co',
        password='Pass1234!',
        empresa=empresa,
    )


def crear_vigencia_fiscal(
    empresa: Empresa,
    anio: int = 2025,
    estado: str = 'ABIERTA',
) -> VigenciaFiscal:
    """Crea una VigenciaFiscal para la empresa dada."""
    extra: dict = {}
    if estado == 'ABIERTA':
        extra['fecha_apertura'] = date(anio, 1, 1)
    return VigenciaFiscal.objects.create(
        empresa=empresa,
        anio=anio,
        estado=estado,
        **extra,
    )


# ---------------------------------------------------------------------------
# Contabilidad: CatalogoContable, TipoComprobante, Comprobante, Asiento
# ---------------------------------------------------------------------------

def crear_catalogo_contable(
    codigo: Optional[str] = None,
    denominacion: str = 'Sueldos y Salarios',
    tipo_entidad: str = 'EICE',
    clase_contable: int = 5,
    nivel: int = 6,
) -> Any:
    """Crea una cuenta en el catálogo contable con código único."""
    from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

    n = _nxt()
    if codigo is None:
        codigo = f'5{n % 100000:05d}'
    else:
        # Ensure uniqueness by appending sequence
        codigo = f'{codigo}-{n % 10000:04d}'
    return CatalogoContable.objects.create(
        codigo=codigo,
        denominacion=denominacion,
        tipo_entidad=tipo_entidad,
        clase_contable=clase_contable,
        nivel=nivel,
    )


def crear_tipo_comprobante(
    empresa: Empresa,
    codigo: str = 'OP',
    nombre: str = 'Obligacion Presupuestal',
) -> Any:
    """Crea un TipoComprobante para una empresa."""
    from apps.contabilidad.infrastructure.models import TipoComprobante

    return TipoComprobante.objects.create(
        empresa=empresa,
        codigo=codigo,
        nombre=nombre,
        consecutivo_actual=0,
    )


def crear_comprobante(
    empresa: Empresa,
    tipo_comprobante: Any = None,
    numero: int = 1,
    concepto: str = 'Comprobante de prueba',
    estado: str = 'BORRADOR',
    vigencia: Optional[int] = None,
) -> Any:
    """Crea un ComprobanteContable."""
    from apps.contabilidad.infrastructure.models import ComprobanteContable

    if tipo_comprobante is None:
        tipo_comprobante = crear_tipo_comprobante(empresa)

    return ComprobanteContable.objects.create(
        empresa=empresa,
        tipo=tipo_comprobante,
        numero=numero,
        concepto=concepto,
        estado=estado,
        vigencia=vigencia or 2025,
    )


def crear_asiento(
    comprobante: Any,
    cuenta: Any,
    debito: Decimal = Decimal('0.00'),
    credito: Decimal = Decimal('0.00'),
    detalle: str = 'Asiento de prueba',
) -> Any:
    """Crea un AsientoContable."""
    from apps.contabilidad.infrastructure.models import AsientoContable

    return AsientoContable.objects.create(
        comprobante=comprobante,
        cuenta=cuenta,
        debito=debito,
        credito=credito,
        detalle=detalle,
    )


def crear_periodo_contable(
    empresa: Empresa,
    vigencia: int = 2025,
    mes: int = 1,
    estado: str = 'PENDIENTE',
) -> Any:
    """Crea un PeriodoContable."""
    from apps.contabilidad.infrastructure.models import PeriodoContable

    extra: dict = {}
    if estado == 'ABIERTO':
        extra['fecha_apertura'] = date(vigencia, mes, 1)
    elif estado == 'CERRADO':
        extra['fecha_apertura'] = date(vigencia, mes, 1)
        extra['fecha_cierre'] = date(vigencia, mes, 28)

    return PeriodoContable.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        mes=mes,
        estado=estado,
        **extra,
    )


def crear_configuracion_contable(empresa: Empresa) -> Any:
    """Crea una ConfiguracionContable para la empresa."""
    from apps.contabilidad.infrastructure.models import ConfiguracionContable

    return ConfiguracionContable.objects.create(
        empresa=empresa,
    )
