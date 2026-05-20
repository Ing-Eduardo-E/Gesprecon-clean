"""
Fábricas de datos de prueba para el módulo presupuestal.

Funciones helper para crear CDPs, RPs, Rubros y entidades relacionadas,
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
_SEQ = [400_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


# ---------------------------------------------------------------------------
# Infraestructura: Empresa, Usuario, Vigencia
# ---------------------------------------------------------------------------

def crear_empresa(tipo: str = 'PUBLICA', tag: str = '') -> Empresa:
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


def crear_usuario(empresa: Empresa, admin: bool = True) -> Any:
    """Crea un Usuario email-based asociado a la empresa.

    Si admin=True, crea con rol ADMIN_GENERAL para que pase HasPermiso.
    """
    from apps.autenticacion.models.autenticacion.rol import Rol

    n = _nxt()
    user = User.objects.create_user(
        email=f'user{n}@test.co',
        password='Pass1234!',
        empresa=empresa,
    )
    if admin:
        rol, _ = Rol.objects.get_or_create(
            codigo='ADMIN_GENERAL',
            defaults={
                'nombre': 'Administrador General',
                'nivel_jerarquico': 2,
                'activo': True,
                'es_sistema': True,
            }
        )
        user.rol = rol
        user.save(update_fields=['rol'])
    return user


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
# Presupuestal: Rubro
# ---------------------------------------------------------------------------

def crear_rubro(
    empresa: Empresa,
    vigencia: int = 2025,
    codigo_completo: Optional[str] = None,
    tipo: str = 'C',
    tipo_presupuesto: str = 'GASTO',
    presupuesto_inicial: Optional[Decimal] = None,
) -> Any:
    """Crea un RubroPresupuestal de tipo Cuenta Final."""
    from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal

    n = _nxt()
    if codigo_completo is None:
        codigo_completo = f'2-1-01-{n:04d}'
    valor = presupuesto_inicial or Decimal('100000000.00')

    return RubroPresupuestal.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        codigo_completo=codigo_completo,
        nivel=4,
        tipo=tipo,
        nombre_cuenta=f'Rubro Prueba {n}',
        tipo_presupuesto=tipo_presupuesto,
        created_by='test-factory',
        presupuesto_inicial=valor,
        presupuesto_actual=valor,
        disponible=valor,
    )


# ---------------------------------------------------------------------------
# Presupuestal: CDP
# ---------------------------------------------------------------------------

def crear_cdp(
    empresa: Empresa,
    vigencia_fiscal: int = 2025,
    valor_total: Optional[Decimal] = None,
    estado: str = 'ELABORADO',
    tipo_operacion: str = 'TP1',
    objeto_gasto: str = 'Gasto de prueba para test',
) -> Any:
    """Crea un CDP con datos válidos."""
    from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
        CertificadoDisponibilidadPresupuestal,
    )

    n = _nxt()
    return CertificadoDisponibilidadPresupuestal.objects.create(
        empresa=empresa,
        numero_cdp=f'CDP-{vigencia_fiscal}-{n:04d}',
        vigencia_fiscal=vigencia_fiscal,
        valor_total=valor_total or Decimal('10000000.00'),
        estado=estado,
        tipo_operacion=tipo_operacion,
        objeto_gasto=objeto_gasto,
        dependencia_solicitante='Secretaria General',
    )


def crear_cdp_detalle(
    cdp: Any,
    rubro: Any,
    valor: Optional[Decimal] = None,
) -> Any:
    """Crea un detalle de CDP vinculado a un rubro."""
    from apps.presupuestal.infrastructure.models.cdp.cdp_detalle_model import CDPDetalle

    valor = valor or cdp.valor_total
    porcentaje = Decimal('100.00')

    return CDPDetalle.objects.create(
        cdp=cdp,
        rubro_presupuestal=rubro,
        valor=valor,
        porcentaje=porcentaje,
    )


# ---------------------------------------------------------------------------
# Presupuestal: RP
# ---------------------------------------------------------------------------

def crear_rp(
    empresa: Empresa,
    vigencia_fiscal: int = 2025,
    valor_cdp_total: Optional[Decimal] = None,
    valor_contrato: Optional[Decimal] = None,
    estado: str = 'BORRADOR',
    tipo_pago: str = 'TP1',
    fuente_financiacion: str = 'FF1',
    numero_contrato: Optional[str] = None,
) -> Any:
    """Crea un RP con datos válidos."""
    from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal

    n = _nxt()
    v_cdp = valor_cdp_total or Decimal('10000000.00')
    v_contrato = valor_contrato or v_cdp

    return RegistroPresupuestal.objects.create(
        empresa=empresa,
        numero_rp=f'RP-{vigencia_fiscal}-{n:04d}',
        vigencia_fiscal=vigencia_fiscal,
        valor_cdp_total=v_cdp,
        valor_contrato=v_contrato,
        estado=estado,
        tipo_pago=tipo_pago,
        fuente_financiacion=fuente_financiacion,
        objeto_contrato=f'Contrato de prueba {n}',
        numero_contrato=numero_contrato or f'CT-{n}',
    )


def crear_rp_detalle_cdp(rp: Any, cdp: Any, valor: Optional[Decimal] = None) -> Any:
    """Crea un RPDetalleCDP vinculando un RP con un CDP."""
    from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import RPDetalleCDP

    return RPDetalleCDP.objects.create(
        rp=rp,
        cdp=cdp,
        valor_comprometido=valor or cdp.valor_total,
    )


def crear_rp_detalle_rubro(rp: Any, rubro: Any, valor: Optional[Decimal] = None) -> Any:
    """Crea un RPDetalleRubro distribuyendo valor del RP en un rubro."""
    from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import RPDetalleRubro

    return RPDetalleRubro.objects.create(
        rp=rp,
        rubro_presupuestal=rubro,
        valor=valor or rp.valor_contrato,
        porcentaje=Decimal('100.00'),
    )


def crear_beneficiario(empresa: Empresa) -> Any:
    """Crea un Beneficiario para asociar con un RP."""
    from apps.beneficiarios.models import Beneficiario

    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion='CC',
        numero_identificacion=str(n),
        tipo_persona='NATURAL',
        primer_nombre='Contratista',
        primer_apellido='Test',
        tipo_beneficiario='CONTRATISTA',
        direccion='Calle 1 No 2-3',
        created_by='test-factory',
    )
