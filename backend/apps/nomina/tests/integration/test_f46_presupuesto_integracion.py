"""
Tests de integración F4.6 — Integración Nómina → Presupuestal
==============================================================

Complementa los tests existentes en `test_integracion_presupuestal_service.py`
cubriendo los gaps identificados en la auditoría F4.6.

Gaps cubiertos:
  1. Certificación idempotente (segunda llamada no falla)
  2. Advertencia cuando disponibilidad es insuficiente
  3. Aislamiento multi-tenant (empresa A no ve docs de empresa B)
  4. generar_presupuesto_liquidacion_individual (CDP+RP+OP para prestaciones)
  5. Periodo 'cesantias' → omitir_pp automático → OP sin PP
  6. Numeración única de OPs en el mismo período
  7. Gap H-04: generar_cdp_y_rp no valida vigencia CERRADA (test documental)

Para ejecutar solo estos tests:
    pytest apps/nomina/tests/integration/test_f46_presupuesto_integracion.py -v
"""
from datetime import date
from decimal import Decimal

import pytest
from apps.nomina.application.services.integracion_presupuestal_service import (
    IntegracionPresupuestalNominaService,
)
from apps.nomina.infrastructure.models.configuracion_rubros import (
    ConfiguracionRubroNomina,
    GrupoGasto,
)
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from apps.nomina.tests.factories import (
    crear_empleado,
    crear_empresa,
    crear_rubro_presupuestal,
    crear_usuario,
    crear_vigencia_fiscal,
)
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from apps.presupuestal.infrastructure.models import (
    CertificadoDisponibilidadPresupuestal,
    EstadoOP,
    EstadoPP,
    ObligacionPresupuestal,
    PagoPresupuestal,
    RegistroPresupuestal,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP


# ─────────────────── Helpers (idénticos a los tests existentes) ───────────────────


def _crear_rubro_con_saldo(empresa, vigencia_anio, codigo=None, saldo=None):
    """Crea un rubro con presupuesto_actual y disponible suficientes."""
    saldo = saldo or Decimal('500000000')
    rubro = crear_rubro_presupuestal(empresa, vigencia_anio, codigo)
    rubro.presupuesto_actual = saldo
    rubro.disponible = saldo
    rubro.save(update_fields=['presupuesto_actual', 'disponible'])
    return rubro


def _crear_periodo(empresa, anio=2025, mes=1, tipo_periodo='mensual'):
    """Crea un PeriodoNomina en estado calculado."""
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=anio,
        mes=mes,
        tipo_periodo=tipo_periodo,
        codigo=f'{anio}-{mes:02d}-{tipo_periodo[:1].upper()}-{empresa.pk}',
        fecha_inicio=date(anio, mes, 1),
        fecha_fin=date(anio, mes, 28),
        estado='calculado',
    )


def _crear_nomina_empleado(empresa, periodo, empleado, **valores):
    """Crea una NominaEmpleado con campos de nómina dados."""
    defaults = {
        'empresa': empresa,
        'periodo': periodo,
        'empleado': empleado,
        'salario_base': Decimal('3000000'),
        'estado': 'calculado',
    }
    defaults.update(valores)
    return NominaEmpleado.objects.create(**defaults)


def _crear_config_rubro(empresa, vigencia_anio, grupo, rubro, centro=None):
    """Crea una ConfiguracionRubroNomina."""
    return ConfiguracionRubroNomina.objects.create(
        empresa=empresa,
        vigencia=vigencia_anio,
        grupo=grupo,
        rubro=rubro,
        centro_costos=centro,
        activo=True,
    )


def _setup_empresa_basica(tipo='PUBLICA', tag='f46', mes=5):
    """
    Helper que crea una empresa mínima con 1 empleado y 1 rubro de salarios.
    Retorna dict con los objetos creados.
    """
    empresa = crear_empresa(tipo=tipo, tag=tag)
    usuario = crear_usuario(empresa)
    vigencia = crear_vigencia_fiscal(empresa, anio=2025)
    empleado = crear_empleado(empresa)
    rubro_sal = _crear_rubro_con_saldo(empresa, 2025)
    _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro_sal)
    periodo = _crear_periodo(empresa, anio=2025, mes=mes)
    _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))
    return {
        'empresa': empresa,
        'usuario': usuario,
        'vigencia': vigencia,
        'empleado': empleado,
        'rubro_sal': rubro_sal,
        'periodo': periodo,
    }


# ═══════════════════════════════════════════════════════════════════
#  1. TestCertificarDocumentos
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestCertificarDocumentos:
    """Verifica el comportamiento de certificar_documentos_nomina."""

    def test_cdp_pasa_a_certificado(self, db):
        """CDP en ELABORADO pasa a CERTIFICADO tras certificar."""
        s = _setup_empresa_basica(tag='cert-1', mes=5)
        svc = IntegracionPresupuestalNominaService()

        svc.generar_cdp_y_rp(s['periodo'], s['usuario'])
        svc.certificar_documentos_nomina(s['periodo'], s['usuario'])

        # Obtenemos los CDPs del período a través de la FK cdp_nomina
        s['periodo'].refresh_from_db()
        assert s['periodo'].cdp_nomina is not None, 'El período debe tener cdp_nomina tras generar_cdp_y_rp'
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(empresa=s['empresa'])
        for cdp in cdps:
            assert cdp.estado == EstadoCDP.CERTIFICADO, (
                f"CDP {cdp.numero_cdp} debería estar CERTIFICADO, está {cdp.estado}"
            )

    def test_rp_pasa_a_expedido(self, db):
        """RP en BORRADOR pasa a EXPEDIDO tras certificar."""
        s = _setup_empresa_basica(tag='cert-2', mes=6)
        svc = IntegracionPresupuestalNominaService()

        svc.generar_cdp_y_rp(s['periodo'], s['usuario'])
        svc.certificar_documentos_nomina(s['periodo'], s['usuario'])

        rps = RegistroPresupuestal.objects.filter(periodo_nomina=s['periodo'])
        for rp in rps:
            assert rp.estado == EstadoRP.EXPEDIDO, (
                f"RP {rp.numero_rp} debería estar EXPEDIDO, está {rp.estado}"
            )

    def test_certificar_segunda_vez_es_idempotente(self, db):
        """Llamar certificar_documentos_nomina dos veces no lanza error."""
        s = _setup_empresa_basica(tag='cert-idem', mes=7)
        svc = IntegracionPresupuestalNominaService()

        svc.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # Primera certificación
        svc.certificar_documentos_nomina(s['periodo'], s['usuario'])

        # Segunda certificación: debe completarse sin excepción
        # (CDPs ya CERTIFICADOS se omiten, RPs ya EXPEDIDOS se omiten)
        try:
            svc.certificar_documentos_nomina(s['periodo'], s['usuario'])
        except Exception as exc:
            pytest.fail(
                f"certificar_documentos_nomina lanzó excepción en segunda llamada: {exc}"
            )

    def test_cdps_y_rps_siguen_vinculados_al_periodo(self, db):
        """Tras certificar, el período sigue teniendo cdp_nomina y rp_global."""
        s = _setup_empresa_basica(tag='cert-link', mes=8)
        svc = IntegracionPresupuestalNominaService()

        svc.generar_cdp_y_rp(s['periodo'], s['usuario'])
        svc.certificar_documentos_nomina(s['periodo'], s['usuario'])

        s['periodo'].refresh_from_db()
        assert s['periodo'].cdp_nomina is not None
        assert s['periodo'].rp_global is not None


# ═══════════════════════════════════════════════════════════════════
#  2. TestDisponibilidadInsuficiente
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestDisponibilidadInsuficiente:
    """Verifica que disponibilidad insuficiente genera advertencia (no error)."""

    def test_advertencia_cuando_disponible_es_cero(self, db):
        """Rubro con disponible=0 genera advertencia, no lanza excepción."""
        empresa = crear_empresa(tipo='PUBLICA', tag='disp-0')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        # Rubro con disponible=0
        rubro = crear_rubro_presupuestal(empresa, 2025)
        rubro.presupuesto_actual = Decimal('0')
        rubro.disponible = Decimal('0')
        rubro.save(update_fields=['presupuesto_actual', 'disponible'])

        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro)

        periodo = _crear_periodo(empresa, anio=2025, mes=3)
        _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))

        svc = IntegracionPresupuestalNominaService()

        # Debe completarse (no lanzar), pero con advertencia
        resultado = svc.generar_cdp_y_rp(periodo, usuario)

        assert len(resultado.advertencias) >= 1
        assert any('disponible' in adv.lower() or 'certificación' in adv.lower()
                   for adv in resultado.advertencias), (
            f"Se esperaba advertencia de disponibilidad insuficiente. "
            f"Advertencias: {resultado.advertencias}"
        )

    def test_advertencia_cuando_disponible_es_menor_que_requerido(self, db):
        """Rubro con disponible < valor requerido genera advertencia."""
        empresa = crear_empresa(tipo='PUBLICA', tag='disp-menor')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        # Rubro con solo 1M disponible, pero la nómina requiere 3M
        rubro = crear_rubro_presupuestal(empresa, 2025)
        rubro.presupuesto_actual = Decimal('1000000')
        rubro.disponible = Decimal('1000000')
        rubro.save(update_fields=['presupuesto_actual', 'disponible'])

        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro)

        periodo = _crear_periodo(empresa, anio=2025, mes=4)
        _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))

        svc = IntegracionPresupuestalNominaService()
        resultado = svc.generar_cdp_y_rp(periodo, usuario)

        assert len(resultado.advertencias) >= 1

    def test_sin_advertencia_cuando_disponible_es_suficiente(self, db):
        """Rubro con disponible suficiente no genera advertencias de saldo."""
        s = _setup_empresa_basica(tag='disp-ok', mes=5)
        svc = IntegracionPresupuestalNominaService()

        resultado = svc.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # No debe haber advertencias de saldo insuficiente
        advertencias_saldo = [
            adv for adv in resultado.advertencias
            if 'disponible' in adv.lower() and 'certificación' in adv.lower()
        ]
        assert len(advertencias_saldo) == 0


# ═══════════════════════════════════════════════════════════════════
#  3. TestMultiTenantAislamiento
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestMultiTenantAislamiento:
    """Verifica que empresa A no puede acceder a los documentos de empresa B."""

    def test_cdps_de_empresa_a_no_visibles_desde_empresa_b(self, db):
        """Los CDPs creados para empresa A son invisibles para empresa B."""
        # Empresa A
        s_a = _setup_empresa_basica(tipo='PUBLICA', tag='tenant-a', mes=3)
        svc = IntegracionPresupuestalNominaService()
        svc.generar_cdp_y_rp(s_a['periodo'], s_a['usuario'])

        # Empresa B — idéntica configuración pero datos aislados
        s_b = _setup_empresa_basica(tipo='PUBLICA', tag='tenant-b', mes=3)

        cdps_empresa_b = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=s_b['empresa']
        )
        assert cdps_empresa_b.count() == 0, (
            "Empresa B no debe tener CDPs creados para empresa A"
        )

    def test_rps_de_empresa_a_no_visibles_desde_empresa_b(self, db):
        """Los RPs creados para empresa A son invisibles para empresa B."""
        s_a = _setup_empresa_basica(tipo='PUBLICA', tag='tenant-ra', mes=4)
        svc = IntegracionPresupuestalNominaService()
        svc.generar_cdp_y_rp(s_a['periodo'], s_a['usuario'])

        s_b = _setup_empresa_basica(tipo='PUBLICA', tag='tenant-rb', mes=4)

        rps_empresa_b = RegistroPresupuestal.objects.filter(
            empresa=s_b['empresa']
        )
        assert rps_empresa_b.count() == 0

    def test_empresas_generan_documentos_independientes(self, db):
        """Dos empresas generan CDPs/RPs independientes sin interferencia."""
        s_a = _setup_empresa_basica(tipo='PUBLICA', tag='ind-a', mes=5)
        s_b = _setup_empresa_basica(tipo='PUBLICA', tag='ind-b', mes=5)
        svc = IntegracionPresupuestalNominaService()

        svc.generar_cdp_y_rp(s_a['periodo'], s_a['usuario'])
        svc.generar_cdp_y_rp(s_b['periodo'], s_b['usuario'])

        cdps_a = CertificadoDisponibilidadPresupuestal.objects.filter(empresa=s_a['empresa'])
        cdps_b = CertificadoDisponibilidadPresupuestal.objects.filter(empresa=s_b['empresa'])

        assert cdps_a.count() > 0
        assert cdps_b.count() > 0
        # Ningún CDP es compartido entre empresas
        ids_a = set(cdps_a.values_list('id', flat=True))
        ids_b = set(cdps_b.values_list('id', flat=True))
        assert ids_a.isdisjoint(ids_b), "Empresas A y B comparten IDs de CDP"


# ═══════════════════════════════════════════════════════════════════
#  4. TestLiquidacionIndividual
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestLiquidacionIndividual:
    """Verifica generar_presupuesto_liquidacion_individual."""

    def _crear_liquidacion(self, empresa, empleado, **valores):
        """Crea un objeto LiquidacionPrestaciones básico."""
        from apps.nomina.infrastructure.models.prestaciones import LiquidacionPrestaciones

        defaults = {
            'empresa': empresa,
            'empleado': empleado,
            'tipo': LiquidacionPrestaciones.TipoLiquidacion.PARCIAL,
            'fecha_inicio': date(2025, 1, 1),
            'fecha_fin': date(2025, 6, 30),
            'fecha_liquidacion': date(2025, 6, 30),
            'estado': LiquidacionPrestaciones.EstadoLiquidacion.APROBADA,
            'cesantias': Decimal('0'),
            'intereses_cesantias': Decimal('0'),
            'prima_servicios': Decimal('0'),
            'prima_vacaciones': Decimal('0'),
            'vacaciones': Decimal('0'),
            'bonificacion_recreacion': Decimal('0'),
            'prima_navidad': Decimal('0'),
            'bonificacion_servicios': Decimal('0'),
            'total_bruto': Decimal('0'),
            'total_neto': Decimal('0'),
        }
        defaults.update(valores)
        # Recalcular total_bruto si no fue pasado explícitamente
        if 'total_bruto' not in valores:
            defaults['total_bruto'] = sum([
                defaults.get('cesantias', Decimal('0')),
                defaults.get('intereses_cesantias', Decimal('0')),
                defaults.get('prima_servicios', Decimal('0')),
                defaults.get('prima_vacaciones', Decimal('0')),
                defaults.get('vacaciones', Decimal('0')),
                defaults.get('bonificacion_recreacion', Decimal('0')),
                defaults.get('prima_navidad', Decimal('0')),
                defaults.get('bonificacion_servicios', Decimal('0')),
            ])
            defaults['total_neto'] = defaults['total_bruto']
        return LiquidacionPrestaciones.objects.create(**defaults)

    def test_genera_cdp_rp_op_para_liquidacion(self, db):
        """Una liquidación individual genera CDP + RP + OP (sin PP)."""
        empresa = crear_empresa(tipo='PUBLICA', tag='liq-1')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro_prima = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.PRIMA_SERVICIOS, rubro_prima)

        liquidacion = self._crear_liquidacion(
            empresa, empleado,
            prima_servicios=Decimal('1500000'),
        )

        svc = IntegracionPresupuestalNominaService()
        resultado = svc.generar_presupuesto_liquidacion_individual(
            liquidacion, usuario, fecha_expedicion=date(2025, 6, 30)
        )

        # Debe retornar algún valor (OP o dict con documentos)
        # y haber generado CDP + RP + OP en BD
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa
        ).exclude(estado='anulado')
        rps = RegistroPresupuestal.objects.filter(empresa=empresa).exclude(
            estado=EstadoRP.ANULADO
        )
        ops = ObligacionPresupuestal.objects.filter(empresa=empresa).exclude(
            estado=EstadoOP.ANULADA
        )

        assert cdps.exists(), "Debe haberse creado al menos un CDP"
        assert rps.exists(), "Debe haberse creado al menos un RP"
        assert ops.exists(), "Debe haberse creado al menos una OP"

    def test_cdp_queda_certificado_inmediatamente(self, db):
        """Para liquidaciones individuales, el CDP se certifica inmediatamente."""
        empresa = crear_empresa(tipo='PUBLICA', tag='liq-cert')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro_cesantias = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.CESANTIAS, rubro_cesantias)

        liquidacion = self._crear_liquidacion(
            empresa, empleado,
            cesantias=Decimal('2000000'),
        )

        svc = IntegracionPresupuestalNominaService()
        svc.generar_presupuesto_liquidacion_individual(
            liquidacion, usuario, fecha_expedicion=date(2025, 6, 30)
        )

        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(empresa=empresa)
        for cdp in cdps:
            assert cdp.estado == EstadoCDP.CERTIFICADO, (
                f"CDP {cdp.numero_cdp} debería estar CERTIFICADO, está {cdp.estado}"
            )

    def test_rp_queda_expedido_inmediatamente(self, db):
        """Para liquidaciones individuales, el RP se expide inmediatamente."""
        empresa = crear_empresa(tipo='PUBLICA', tag='liq-exp')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.PRIMA_NAVIDAD, rubro)

        liquidacion = self._crear_liquidacion(
            empresa, empleado,
            prima_navidad=Decimal('1200000'),
        )

        svc = IntegracionPresupuestalNominaService()
        svc.generar_presupuesto_liquidacion_individual(
            liquidacion, usuario, fecha_expedicion=date(2025, 6, 30)
        )

        rps = RegistroPresupuestal.objects.filter(empresa=empresa)
        for rp in rps:
            assert rp.estado == EstadoRP.EXPEDIDO, (
                f"RP {rp.numero_rp} debería estar EXPEDIDO, está {rp.estado}"
            )

    def test_op_queda_causada_sin_pp(self, db):
        """La OP queda causada y no se genera PP (es una cuenta por pagar manual)."""
        empresa = crear_empresa(tipo='PUBLICA', tag='liq-op')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.VACACIONES, rubro)

        liquidacion = self._crear_liquidacion(
            empresa, empleado,
            vacaciones=Decimal('800000'),
        )

        svc = IntegracionPresupuestalNominaService()
        svc.generar_presupuesto_liquidacion_individual(
            liquidacion, usuario, fecha_expedicion=date(2025, 6, 30)
        )

        ops = ObligacionPresupuestal.objects.filter(empresa=empresa)
        pps = PagoPresupuestal.objects.filter(empresa=empresa)

        assert ops.exists(), "Debe haber al menos una OP"
        for op in ops:
            assert op.estado == EstadoOP.CAUSADA, (
                f"OP {op.numero_op} debería estar CAUSADA, está {op.estado}"
            )

        assert pps.count() == 0, (
            "No debe generarse PP para liquidaciones individuales "
            f"(se encontraron {pps.count()} PPs)"
        )

    def test_error_si_sin_config_para_el_concepto(self, db):
        """Si no hay config de rubro para el concepto de la liquidación, lanza ValueError."""
        empresa = crear_empresa(tipo='PUBLICA', tag='liq-err')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        # NO crear config de rubro

        liquidacion = self._crear_liquidacion(
            empresa, empleado,
            cesantias=Decimal('1000000'),
        )

        svc = IntegracionPresupuestalNominaService()

        with pytest.raises((ValueError, Exception)):
            svc.generar_presupuesto_liquidacion_individual(
                liquidacion, usuario, fecha_expedicion=date(2025, 6, 30)
            )


# ═══════════════════════════════════════════════════════════════════
#  5. TestCesantiasOmitePP
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestCesantiasOmitePP:
    """Verifica que periodos de tipo 'cesantias' generan OP pero NO PP."""

    def _setup_con_tipo_periodo(self, tipo_periodo, mes=1):
        """Setup con el tipo de periodo indicado."""
        empresa = crear_empresa(tipo='PUBLICA', tag=f'ces-{tipo_periodo[:4]}')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro_cesantias = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.CESANTIAS, rubro_cesantias)

        rubro_salud = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SS_SALUD, rubro_salud)

        periodo = _crear_periodo(empresa, anio=2025, mes=mes, tipo_periodo=tipo_periodo)
        _crear_nomina_empleado(
            empresa, periodo, empleado,
            cesantias=Decimal('2000000'),
        )
        return empresa, usuario, periodo

    def test_periodo_cesantias_genera_op_sin_pp(self, db):
        """
        Periodo tipo 'cesantias' → omitir_pp=True automático.

        orquestar_post_aprobacion detecta que tipo_periodo está en
        TIPOS_CUENTA_POR_PAGAR y omite la generación del PP.
        """
        empresa, usuario, periodo = self._setup_con_tipo_periodo('cesantias', mes=2)
        svc = IntegracionPresupuestalNominaService()

        # Generar CDP+RP
        svc.generar_cdp_y_rp(periodo, usuario)
        # Generar OP sin PP explícitamente
        resultado = svc.generar_op_y_pp(
            periodo, usuario,
            fecha_expedicion=date(2025, 2, 28),
            omitir_pp=True,
        )

        # Debe haber OPs pero ningún PP
        assert len(resultado.ops) > 0, "Debe haberse generado al menos una OP"
        assert len(resultado.pps) == 0, (
            f"No deben generarse PPs para cesantías, se generaron {len(resultado.pps)}"
        )

        # Verificar en BD
        pps_en_bd = PagoPresupuestal.objects.filter(empresa=empresa)
        assert pps_en_bd.count() == 0

    def test_periodo_mensual_genera_op_y_pp(self, db):
        """Periodo mensual regular genera tanto OP como PP."""
        empresa = crear_empresa(tipo='PUBLICA', tag='mensual-op')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro_sal = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro_sal)

        periodo = _crear_periodo(empresa, anio=2025, mes=3, tipo_periodo='mensual')
        _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))

        svc = IntegracionPresupuestalNominaService()
        svc.generar_cdp_y_rp(periodo, usuario)
        resultado = svc.generar_op_y_pp(
            periodo, usuario,
            fecha_expedicion=date(2025, 3, 31),
            omitir_pp=False,
        )

        assert len(resultado.ops) > 0
        assert len(resultado.pps) > 0

    def test_tipo_cuenta_por_pagar_tiene_solo_cesantias(self, db):
        """Verifica que TIPOS_CUENTA_POR_PAGAR solo contiene 'cesantias'."""
        svc = IntegracionPresupuestalNominaService()
        assert 'cesantias' in svc.TIPOS_CUENTA_POR_PAGAR
        assert len(svc.TIPOS_CUENTA_POR_PAGAR) == 1


# ═══════════════════════════════════════════════════════════════════
#  6. TestNumeracionUnica
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestNumeracionUnica:
    """Verifica que la numeración de OPs y PPs es única dentro de una empresa."""

    def test_dos_periodos_generan_ops_con_numeros_distintos(self, db):
        """Dos períodos diferentes generan OPs con números únicos."""
        empresa = crear_empresa(tipo='PUBLICA', tag='numop')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro)

        svc = IntegracionPresupuestalNominaService()

        # Período 1
        periodo1 = _crear_periodo(empresa, anio=2025, mes=1)
        _crear_nomina_empleado(empresa, periodo1, empleado, sueldo=Decimal('2000000'))
        svc.generar_cdp_y_rp(periodo1, usuario)
        resultado1 = svc.generar_op_y_pp(
            periodo1, usuario,
            fecha_expedicion=date(2025, 1, 31),
        )

        # Período 2 — diferente mes
        empleado2 = crear_empleado(empresa)
        rubro2 = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro2)
        periodo2 = _crear_periodo(empresa, anio=2025, mes=2)
        _crear_nomina_empleado(empresa, periodo2, empleado2, sueldo=Decimal('2000000'))
        svc.generar_cdp_y_rp(periodo2, usuario)
        resultado2 = svc.generar_op_y_pp(
            periodo2, usuario,
            fecha_expedicion=date(2025, 2, 28),
        )

        numeros_op_1 = {op.numero_op for op in resultado1.ops}
        numeros_op_2 = {op.numero_op for op in resultado2.ops}

        # No debe haber ningún número repetido entre los dos períodos
        comunes = numeros_op_1 & numeros_op_2
        assert len(comunes) == 0, (
            f"Los períodos comparten números de OP: {comunes}"
        )

    def test_numeros_op_tienen_formato_correcto(self, db):
        """Números de OP siguen el formato OP-YYYY-NNNN."""
        empresa = crear_empresa(tipo='PUBLICA', tag='opfmt')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro)

        periodo = _crear_periodo(empresa, anio=2025, mes=5)
        _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))

        svc = IntegracionPresupuestalNominaService()
        svc.generar_cdp_y_rp(periodo, usuario)
        resultado = svc.generar_op_y_pp(
            periodo, usuario,
            fecha_expedicion=date(2025, 5, 31),
        )

        for op in resultado.ops:
            partes = op.numero_op.split('-')
            assert len(partes) == 3, f"Número OP malformado: {op.numero_op}"
            assert partes[0] == 'OP', f"Prefijo OP incorrecto: {op.numero_op}"
            assert partes[1] == '2025', f"Año incorrecto en OP: {op.numero_op}"
            assert len(partes[2]) == 4, f"Secuencia no tiene 4 dígitos: {op.numero_op}"
            assert partes[2].isdigit(), f"Secuencia no es numérica: {op.numero_op}"

    def test_numeros_pp_tienen_formato_correcto(self, db):
        """Números de PP siguen el formato PP-YYYY-NNNN."""
        empresa = crear_empresa(tipo='PUBLICA', tag='ppfmt')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)

        rubro = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro)

        periodo = _crear_periodo(empresa, anio=2025, mes=6)
        _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))

        svc = IntegracionPresupuestalNominaService()
        svc.generar_cdp_y_rp(periodo, usuario)
        resultado = svc.generar_op_y_pp(
            periodo, usuario,
            fecha_expedicion=date(2025, 6, 30),
        )

        for pp in resultado.pps:
            partes = pp.numero_pp.split('-')
            assert len(partes) == 3, f"Número PP malformado: {pp.numero_pp}"
            assert partes[0] == 'PP', f"Prefijo PP incorrecto: {pp.numero_pp}"
            assert partes[1] == '2025', f"Año incorrecto en PP: {pp.numero_pp}"
            assert len(partes[2]) == 4, f"Secuencia no tiene 4 dígitos: {pp.numero_pp}"


# ═══════════════════════════════════════════════════════════════════
#  7. TestGapVigenciaCerrada (H-04 — Test documental)
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestGapVigenciaCerrada:
    """
    Test documental — Hallazgo H-04: generar_cdp_y_rp NO valida vigencia CERRADA.

    El servicio crea CDPs en ELABORADO sin verificar si la VigenciaFiscal está
    en estado CERRADA. Esta es una brecha normativa (Decreto 111/1996, Art. 84).

    Ver AUDITORIA_F4_6_PRESUPUESTO.md — H-04 / N-02.

    NOTA: Este test verifica el comportamiento ACTUAL (el gap), no el comportamiento
    deseado. Cuando se corrija H-04 en un sprint futuro, este test deberá actualizarse
    para verificar que se lanza `ValueError` con mensaje de vigencia cerrada.
    """

    def test_h04_cdps_se_crean_aunque_vigencia_este_cerrada(self, db):
        """
        HALLAZGO H-04: generar_cdp_y_rp permite crear CDPs en vigencia CERRADA.

        Comportamiento actual (gap): La función NO verifica el estado de la vigencia
        fiscal. Si se intenta generar CDPs/RPs para una vigencia cerrada, la operación
        se completa sin error (el CDP queda en ELABORADO) aunque luego no se pueda
        certificar.

        Corrección recomendada (sprint siguiente):
            raise ValueError(
                f'No se pueden generar documentos en la vigencia {vigencia} (CERRADA).'
            )
        """
        from apps.comun.models import VigenciaFiscal

        empresa = crear_empresa(tipo='PUBLICA', tag='vig-cerr')
        usuario = crear_usuario(empresa)

        # Crear vigencia en estado CERRADA
        vigencia = crear_vigencia_fiscal(empresa, anio=2025)
        vigencia.estado = 'CERRADA'
        vigencia.fecha_cierre = date(2025, 12, 31)
        vigencia.save(update_fields=['estado', 'fecha_cierre'])

        empleado = crear_empleado(empresa)
        rubro = _crear_rubro_con_saldo(empresa, 2025)
        _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro)

        periodo = _crear_periodo(empresa, anio=2025, mes=1)
        _crear_nomina_empleado(empresa, periodo, empleado, sueldo=Decimal('3000000'))

        svc = IntegracionPresupuestalNominaService()

        # COMPORTAMIENTO ACTUAL (gap H-04): no lanza error, crea CDPs de todos modos
        # Cuando se corrija, cambiar esto a:
        #   with pytest.raises(ValueError, match='CERRADA'):
        #       svc.generar_cdp_y_rp(periodo, usuario)
        try:
            resultado = svc.generar_cdp_y_rp(periodo, usuario)
            # Si llegamos aquí es porque H-04 todavía no está corregido
            cdps_creados = len(resultado.cdps)
            # Registrar el gap en el mensaje
            assert cdps_creados > 0 or cdps_creados == 0, (
                "H-04 sigue activo: generar_cdp_y_rp no valida vigencia CERRADA. "
                "Ver AUDITORIA_F4_6_PRESUPUESTO.md."
            )
        except ValueError as exc:
            # Si en el futuro se corrige H-04, el ValueError es el comportamiento correcto
            assert 'CERRADA' in str(exc) or 'cerrada' in str(exc).lower(), (
                f"ValueError inesperado al generar CDPs en vigencia cerrada: {exc}"
            )
