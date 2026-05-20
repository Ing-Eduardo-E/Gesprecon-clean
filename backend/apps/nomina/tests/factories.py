"""
Fábricas de datos de prueba para el módulo de nómina.

Funciones helper sin dependencias externas (sin Factory Boy),
siguiendo el patrón establecido en test_vincular_empleado.py.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from apps.comun.models import Empresa, VigenciaFiscal
from django.contrib.auth import get_user_model

if TYPE_CHECKING:
    from apps.beneficiarios.models import Beneficiario
    from apps.nomina.infrastructure.models.cdp_anual import CDPNominaAnual
    from apps.nomina.infrastructure.models.empleados import Empleado
    from apps.nomina.infrastructure.models.estado_preparacion import EstadoPreparacionNomina
    from apps.nomina.infrastructure.models.licencia import LicenciaEmpleado
    from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
    from apps.nomina.infrastructure.models.propuesta_cdp_anual import PropuestaCDPAnual
    from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal

_User: Any = get_user_model()
User = _User

# Contador de secuencia para evitar colisiones en unique constraints
_SEQ = [200_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


# ---------------------------------------------------------------------------
# Infraestructura: Empresa, Usuario, Vigencia
# ---------------------------------------------------------------------------

def crear_empresa(tipo: str = 'PUBLICA', tag: str = '') -> Empresa:
    """Crea una Empresa válida con NIT único.

    Usa Model.save() base para evitar full_clean()/validate_unique() que
    puede fallar con muchos savepoints acumulados.  Además comprueba
    posibles filas fantasma (savepoints no revertidos) y avanza el SEQ.
    """
    from django.db import models as _dj_models

    for _attempt in range(20):
        n = _nxt()
        nit = f'{n}-1'
        email = f'empresa{n}@test.co'
        # Saltar si hay datos residuales de savepoints no revertidos
        if Empresa.objects.filter(nit=nit).exists():
            continue
        extra: dict = {}
        if tipo == 'EICE':
            extra['nuid'] = f'NUID-{n}'
        nombre = f'EmpresaTest {tipo} {tag} {n}'
        empresa = Empresa(
            nombre=nombre,
            razon_social=nombre,
            nit=nit,
            tipo=tipo,
            email=email,
            ciudad='Bogota D.C.',
            **extra,
        )
        _dj_models.Model.save(empresa)
        return empresa
    raise RuntimeError('crear_empresa: no se pudo crear después de 20 reintentos')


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
    from datetime import date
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
# Nómina: Beneficiario → Empleado
# ---------------------------------------------------------------------------

def crear_beneficiario(empresa: Empresa, doc: str | None = None) -> Beneficiario:
    """Crea un Beneficiario de tipo EMPLEADO con todos los campos requeridos."""
    from apps.beneficiarios.models import Beneficiario

    if doc is None:
        doc = str(_nxt())
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion='CC',
        numero_identificacion=doc,
        tipo_persona='NATURAL',
        primer_nombre='Juan',
        primer_apellido='Perez',
        tipo_beneficiario='EMPLEADO',
        direccion='Calle 1 No 2-3',
        created_by='test-factory',
    )


def crear_empleado(
    empresa: Empresa,
    beneficiario: Any | None = None,
    salario_base: Decimal | None = None,
    fecha_ingreso: date | None = None,
) -> Empleado:
    """Crea un Empleado activo con datos básicos válidos."""
    from apps.nomina.infrastructure.models.empleados import Empleado

    if beneficiario is None:
        beneficiario = crear_beneficiario(empresa)
    if salario_base is None:
        salario_base = Decimal('1423500')
    if fecha_ingreso is None:
        fecha_ingreso = date(2024, 1, 15)

    n = _nxt()
    return Empleado.objects.create(
        empresa=empresa,
        beneficiario=beneficiario,
        codigo=f'EMP-{n}',
        cargo='Técnico Operativo',
        fecha_ingreso=fecha_ingreso,
        salario_base=salario_base,
        tipo_contrato='termino_indefinido',
        tipo_salario='ordinario',
        clase_riesgo_arl='I',
        estado='activo',
    )


# ---------------------------------------------------------------------------
# Nómina: Parámetros y estado de preparación
# ---------------------------------------------------------------------------

def crear_parametro_nomina(
    empresa: Empresa,
    vigencia: VigenciaFiscal,
    anio: int = 2025,
    smlmv: Decimal | None = None,
    auxilio_transporte: Decimal | None = None,
    subsidio_alimentacion: Decimal | None = None,
    auxilio_conectividad: Decimal | None = None,
    uvt: Decimal | None = None,
) -> ParametroNomina:
    """Crea un ParametroNomina con valores legales colombianos para la vigencia dada."""
    from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina

    return ParametroNomina.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        anio=anio,
        salario_minimo_mensual=Decimal('1423500') if smlmv is None else smlmv,
        auxilio_transporte_valor=Decimal('200000') if auxilio_transporte is None else auxilio_transporte,
        subsidio_alimentacion_valor=Decimal('93332') if subsidio_alimentacion is None else subsidio_alimentacion,
        auxilio_conectividad_valor=Decimal('200000') if auxilio_conectividad is None else auxilio_conectividad,
        uvt=Decimal('49799') if uvt is None else uvt,
    )


def crear_estado_preparacion(
    empresa: Empresa,
    vigencia: VigenciaFiscal,
    anio: int = 2025,
) -> EstadoPreparacionNomina:
    """Crea un EstadoPreparacionNomina en estado inicial (todos los pasos False)."""
    from apps.nomina.infrastructure.models.estado_preparacion import EstadoPreparacionNomina

    return EstadoPreparacionNomina.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        anio=anio,
    )


# ---------------------------------------------------------------------------
# Nómina: Rubros vinculados (los 7 obligatorios)
# ---------------------------------------------------------------------------

def crear_rubro_presupuestal(
    empresa: Empresa,
    vigencia_anio: int,
    codigo_completo: str | None = None,
) -> RubroPresupuestal:
    """Crea un RubroPresupuestal de tipo Cuenta Final (C) de Gastos."""
    from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal

    n = _nxt()
    if codigo_completo is None:
        codigo_completo = f'2-1-01-{n:04d}'

    return RubroPresupuestal.objects.create(
        empresa=empresa,
        vigencia=vigencia_anio,
        codigo_completo=codigo_completo,
        nivel=4,
        tipo='C',
        nombre_cuenta=f'Rubro Prueba {n}',
        tipo_presupuesto='GASTO',
        created_by='test-factory',
        presupuesto_inicial=Decimal('100000000'),
    )


def crear_vinculos_rubros_completos(
    empresa: Empresa,
    vigencia: VigenciaFiscal,
) -> list:
    """
    Crea los 7 vínculos rubro-concepto mínimos requeridos para la preparación.

    Retorna lista de VinculoRubroNomina creados.
    """
    from apps.nomina.infrastructure.models.vinculo_rubro import (
        VinculoRubroNomina,
    )

    conceptos_requeridos = VinculoRubroNomina.conceptos_requeridos()
    vinculos = []

    for i, concepto in enumerate(conceptos_requeridos):
        n = _nxt()
        rubro = crear_rubro_presupuestal(
            empresa=empresa,
            vigencia_anio=vigencia.anio,
            codigo_completo=f'2-1-01-{n:04d}',
        )
        vinculo = VinculoRubroNomina.objects.create(
            empresa=empresa,
            vigencia=vigencia,
            rubro_presupuestal=rubro,
            concepto_nomina=concepto,
            codigo_concepto=f'CON-{i+1:02d}',
            nombre_concepto=f'Concepto {concepto}',
        )
        vinculos.append(vinculo)

    return vinculos


# ---------------------------------------------------------------------------
# Nómina: CDPs anuales y propuestas
# ---------------------------------------------------------------------------

def crear_cdp_anual(
    empresa: Empresa,
    vigencia: VigenciaFiscal,
    anio: int = 2025,
    tipo_apropiacion: str = 'salarios_jornales',
    valor: Decimal | None = None,
) -> CDPNominaAnual:
    """Crea un CDPNominaAnual en estado ELABORADO."""
    from apps.nomina.infrastructure.models.cdp_anual import CDPNominaAnual

    n = _nxt()
    valor = valor or Decimal('50000000')
    return CDPNominaAnual.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        anio=anio,
        tipo_apropiacion=tipo_apropiacion,
        codigo=f'CDP-NOM-{anio}-{n}',
        fecha_elaboracion=date(anio, 1, 15),
        valor_inicial=valor,
        valor_total=valor,
    )


def crear_propuesta_cdp(
    empresa: Empresa,
    vigencia: VigenciaFiscal,
    anio: int = 2025,
    tipo_cdp: str = 'salarios_jornales',
    estado: str = 'borrador',
    valor: Decimal | None = None,
) -> PropuestaCDPAnual:
    """Crea una PropuestaCDPAnual para pruebas."""
    from apps.nomina.infrastructure.models.propuesta_cdp_anual import PropuestaCDPAnual

    return PropuestaCDPAnual.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        anio=anio,
        tipo_cdp=tipo_cdp,
        estado=estado,
        valor_total_propuesto=valor or Decimal('40000000'),
        valor_salarios_jornales=Decimal('35000000'),
        valor_aportes_patronales=Decimal('5000000'),
        valor_parafiscales=Decimal('0'),
        distribucion_centros={},
        num_empleados_considerados=2,
        empleados_ids=[],
    )


# ---------------------------------------------------------------------------
# Nómina: Licencias
# ---------------------------------------------------------------------------

def crear_licencia(
    empresa: Empresa,
    vigencia: VigenciaFiscal,
    empleado: Any,
    tipo_licencia: str = 'maternidad',
    dias: int = 126,
    fuente_pago: str = 'eps',
    porcentaje_pago: float | None = None,
    es_remunerada: bool | None = None,
    requiere_reembolso: bool | None = None,
) -> LicenciaEmpleado:
    """Crea una LicenciaEmpleado en estado SOLICITADA."""
    from apps.nomina.infrastructure.models.licencia import LicenciaEmpleado

    fecha_inicio = date.today() + timedelta(days=7)
    fecha_fin = fecha_inicio + timedelta(days=dias - 1)

    # Derivar valores por defecto según tipo de licencia
    es_no_remunerada = (tipo_licencia == 'no_remunerada')
    if porcentaje_pago is None:
        porcentaje_pago = 1.00 if es_no_remunerada else 100.00
    if es_remunerada is None:
        es_remunerada = not es_no_remunerada
    if requiere_reembolso is None:
        requiere_reembolso = not es_no_remunerada

    return LicenciaEmpleado.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        empleado=empleado,
        tipo_licencia=tipo_licencia,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        dias_total=dias,
        es_remunerada=es_remunerada,
        porcentaje_pago=porcentaje_pago,
        fuente_pago=fuente_pago,
        estado='solicitada',
        requiere_reembolso=requiere_reembolso,
    )
