"""
Tests de integración: vincular Beneficiario → Empleado de nómina.

Cubre los 3 bugs encontrados y corregidos:
  Bug #1 (400): Frontend enviaba 'centro_costo' (string) al IntegerField del serializer.
  Bug #2 (500): MultipleObjectsReturned al no filtrar CentroCostoModel por tipo_entidad.
  Bug #3 (silencioso): data.pop('centro_costo') borraba el objeto CentroCostoModel recién
        resuelto antes de que llegara a Empleado.objects.create().

Correcciones 1-5 implementadas:
  Corrección 1: valida SMLMV contra ParametroNomina (por empresa+vigencia).
  Corrección 2: bloquea subsidio_transporte cuando salario > 2×SMLMV.
  Corrección 3: exclusión mutua subsidio_transporte / auxilio_conectividad.
  Corrección 4: crea HistoricoCentroCostos al vincular (solo EICE con CC).
  Corrección 5: SS obligatoria (EPS, AFP, Cesantías, Caja, ARL).

Para ejecutar:
    python manage.py test apps.nomina.tests.test_vincular_empleado -v 2 --keepdb
"""

from decimal import Decimal

from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa, VigenciaFiscal
from apps.nomina.infrastructure.models.catalogos import (
    ARL,
    EPS,
    CajaCompensacion,
    FondoCesantias,
    FondoPension,
)
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from apps.nomina.presentation.serializers.empleado_serializers import EmpleadoVincularSerializer
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()   # → apps.autenticacion.models.Usuario (email-based, sin username)

# ---------------------------------------------------------------------------
# Contadores de secuencia para evitar unique-constraint entre tests
# ---------------------------------------------------------------------------
_SEQ = [900_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


# ---------------------------------------------------------------------------
# Constantes de referencia Colombia 2025
# ---------------------------------------------------------------------------
SMLMV_2025 = Decimal('1423500')
AUX_TRANSPORTE_2025 = Decimal('200000')
UVT_2025 = Decimal('49799')


# ---------------------------------------------------------------------------
# Helpers de fixtures
# ---------------------------------------------------------------------------

def _crear_empresa(tipo: str = 'PUBLICA', tag: str = '') -> Empresa:
    """Crea una Empresa con NIT válido (>=9 dígitos + dígito verificación)."""
    n = _nxt()
    return Empresa.objects.create(
        nombre=f'EmpresaTest {tipo} {tag} {n}',
        nit=f'{n}-1',           # formato: 9+ dígitos + -1
        tipo=tipo,
        email=f'emp{n}@test.co',
        ciudad='Bogota D.C.',
    )


def _crear_usuario(empresa: Empresa) -> User:
    """Crea un Usuario con email único asociado a la empresa."""
    n = _nxt()
    return User.objects.create_user(
        email=f'user{n}@test.co',
        password='Pass1234!',
        empresa=empresa,
    )


def _crear_beneficiario(empresa: Empresa, doc: str = None,
                         tipo: str = 'EMPLEADO',
                         created_by: str = 'test-system') -> Beneficiario:
    """
    Crea un Beneficiario con todos los campos requeridos por full_clean().
    El modelo exige: tipo_persona, direccion, created_by.
    """
    if doc is None:
        doc = str(_nxt())
    # Para EMPLEADO → tipo_persona = NATURAL (persona con nombre/apellido)
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion='CC',
        numero_identificacion=doc,
        tipo_persona='NATURAL',
        primer_nombre='Juan',
        primer_apellido='Perez',
        tipo_beneficiario=tipo,
        direccion='Calle 1 No 2-3',
        created_by=created_by,
    )


def _crear_ss_minima() -> dict:
    """Crea catálogos de seguridad social mínimos para tests.

    Retorna un dict con claves: eps, afp, ces, caja, arl.
    """
    n = _nxt()
    eps  = EPS.objects.create(codigo=f'E{n}',  nombre=f'EPS Test {n}')
    afp  = FondoPension.objects.create(codigo=f'A{n}', nombre=f'AFP Test {n}')
    ces  = FondoCesantias.objects.create(codigo=f'C{n}', nombre=f'Cesantías Test {n}')
    caja = CajaCompensacion.objects.create(codigo=f'J{n}', nombre=f'Caja Test {n}')
    arl  = ARL.objects.create(codigo=f'R{n}', nombre=f'ARL Test {n}')
    return {'eps': eps, 'afp': afp, 'ces': ces, 'caja': caja, 'arl': arl}


def _crear_parametros_anuales(
    empresa: Empresa,
    anio: int = 2025,
    smlmv: Decimal = None,
) -> ParametroNomina:
    """Crea ParametroNomina con valores Colombia 2025 por defecto para la empresa dada."""
    smlmv = smlmv or SMLMV_2025
    vigencia, _ = VigenciaFiscal.objects.get_or_create(
        empresa=empresa,
        anio=anio,
        defaults={'estado': 'ABIERTA', 'fecha_apertura': f'{anio}-01-01'},
    )
    return ParametroNomina.objects.create(
        empresa=empresa,
        vigencia=vigencia,
        anio=anio,
        salario_minimo_mensual=smlmv,
        auxilio_transporte_valor=AUX_TRANSPORTE_2025,
        subsidio_alimentacion_valor=Decimal('93332'),
        auxilio_conectividad_valor=Decimal('200000'),
        uvt=UVT_2025,
    )


def _payload_base(beneficiario_id: int, codigo: str = 'EMP-001', ss: dict = None) -> dict:
    """
    Payload mínimo tal como lo envía el frontend VincularEmpleadoModal.tsx.
    Pasa ss=<dict devuelto por _crear_ss_minima()> para incluir las afiliaciones
    de seguridad social obligatorias. Si ss=None se omiten (para tests de rechazo).
    """
    payload: dict = {
        'beneficiario_id': beneficiario_id,
        'codigo': codigo,
        'cargo': 'Tecnico Operativo',
        'fecha_ingreso': '2025-01-15',
        'salario_base': '1423500',
        'tipo_contrato': 'termino_indefinido',
        'tipo_salario': 'ordinario',
        'clase_riesgo_arl': 'I',
        'area': '',
        'centro_costo_codigo': '',    # string → el serializer lo convierte a None
    }
    if ss is not None:
        payload['eps_id']              = ss['eps'].id
        payload['fondo_pension_id']    = ss['afp'].id
        payload['fondo_cesantias_id']  = ss['ces'].id
        payload['caja_compensacion_id'] = ss['caja'].id
        payload['arl_id']              = ss['arl'].id
    return payload


# ===========================================================================
# TestCase 1: Tests unitarios del serializer
# ===========================================================================

class TestEmpleadoVincularSerializer(TestCase):
    """
    Tests unitarios de EmpleadoVincularSerializer.
    Validan la lógica de validación y creación sin pasar por HTTP.
    """

    def setUp(self):
        self.empresa = _crear_empresa(tag='SER')
        self.beneficiario = _crear_beneficiario(self.empresa)
        self.ctx = {'empresa_id': self.empresa.id}
        self.ss = _crear_ss_minima()
        self.params = _crear_parametros_anuales(self.empresa, anio=2025)

    # ── Bug #1: 'centro_costo_codigo' reemplaza a 'centro_costo' (IntegerField)

    def test_serializer_acepta_centro_costo_codigo_vacio(self):
        """Sin CC seleccionado el payload debe ser válido (campo opcional)."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    def test_serializer_no_levanta_excepcion_no_capturada(self):
        """
        Bug #2: is_valid() no debe lanzar excepciones no controladas (500).
        """
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        try:
            ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
            ser.is_valid()
        except Exception as exc:
            self.fail(f'is_valid() lanzó excepción inesperada: {exc}')

    # ── Bug #3: create() debe recibir centro_costo=None, no crash

    def test_create_sin_cc_crea_empleado_correctamente(self):
        """
        Bug #3: save() no debe fallar ni dejar centro_costo como entero sin resolver.
        El Empleado debe quedar con centro_costo=None.
        """
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

        empleado = ser.save()

        self.assertIsInstance(empleado, Empleado)
        self.assertEqual(empleado.beneficiario, self.beneficiario)
        self.assertEqual(empleado.codigo, 'EMP-001')
        self.assertEqual(empleado.salario_base, Decimal('1423500'))
        self.assertIsNone(empleado.centro_costo)   # Bug #3 corregido

    def test_validated_data_tiene_centro_costo_none_cuando_codigo_vacio(self):
        """Cuando centro_costo_codigo='', validated_data['centro_costo'] debe ser None."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')
        self.assertIsNone(ser.validated_data.get('centro_costo'))

    # ── Validaciones de negocio ──────────────────────────────────────────────

    def test_doble_vinculacion_rechazada(self):
        """Un beneficiario ya vinculado no puede vincularse de nuevo."""
        ser1 = EmpleadoVincularSerializer(
            data=_payload_base(self.beneficiario.id, ss=self.ss), context=self.ctx
        )
        self.assertTrue(ser1.is_valid(), msg=ser1.errors)
        ser1.save()

        ss2 = _crear_ss_minima()
        payload2 = _payload_base(self.beneficiario.id, codigo='EMP-002', ss=ss2)
        ser2 = EmpleadoVincularSerializer(data=payload2, context=self.ctx)
        self.assertFalse(ser2.is_valid(), 'Debe rechazar la doble vinculación')

    def test_codigo_duplicado_en_misma_empresa_rechazado(self):
        """El código de empleado debe ser único por empresa."""
        ser1 = EmpleadoVincularSerializer(
            data=_payload_base(self.beneficiario.id, ss=self.ss), context=self.ctx
        )
        self.assertTrue(ser1.is_valid(), msg=ser1.errors)
        ser1.save()

        bene2 = _crear_beneficiario(self.empresa)
        ss2 = _crear_ss_minima()
        payload2 = _payload_base(bene2.id, codigo='EMP-001', ss=ss2)
        ser2 = EmpleadoVincularSerializer(data=payload2, context=self.ctx)
        self.assertFalse(ser2.is_valid())
        self.assertIn('codigo', ser2.errors)

    def test_salario_base_cero_rechazado(self):
        """Salario base de 0 debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['salario_base'] = '0'
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('salario_base', ser.errors)

    def test_tipo_contrato_invalido_rechazado(self):
        """Un tipo_contrato no reconocido debe ser rechazado por el choice field."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['tipo_contrato'] = 'TIPO_INVENTADO'
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('tipo_contrato', ser.errors)

    def test_beneficiario_tipo_tercero_rechazado(self):
        """Un beneficiario de tipo TERCERO no debe poder vincularse a nómina."""
        tercero = _crear_beneficiario(self.empresa, tipo='TERCERO')
        payload = _payload_base(tercero.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid(), 'TERCERO no debe poder vincularse a nomina')

    def test_beneficiario_de_otra_empresa_rechazado(self):
        """Un beneficiario de otra empresa no debe poder vincularse."""
        otra = _crear_empresa(tag='OTRA')
        bene_otro = _crear_beneficiario(otra)
        payload = _payload_base(bene_otro.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid(), 'Beneficiario de otra empresa no debe ser válido')

    # ── Corrección 1: SMLMV (requiere ParametroNomina por empresa+vigencia) ───

    def test_acepta_sin_parametros_nomina_configurados(self):
        """Si la empresa no tiene ParametroNomina, la validación SMLMV se omite
        (no bloquea). El admin debe configurar los parámetros en el onboarding;
        si aún no lo hizo, el sistema no impide la vinculación de empleados.
        """
        ParametroNomina.objects.filter(empresa=self.empresa).delete()
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Sin parámetros debe aceptar. Errores: {ser.errors}')

    def test_acepta_fecha_ingreso_historica_con_params_vigentes(self):
        """Fecha de ingreso histórica (ej: 2024) no debe bloquear si hay params vigentes.

        Caso real: Personero nombrado el 01-03-2024, app operando desde 2025.
        Los params de 2025 deben usarse para la validación del SMLMV.
        """
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['fecha_ingreso'] = '2024-03-01'   # Histórica: no hay params 2024
        payload['salario_base'] = str(SMLMV_2025)  # Salario válido respecto a 2025
        # Hay params 2025 en la BD (setUp los crea). El serializer debe usar esos.
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Fecha histórica debe aceptarse. Errores: {ser.errors}')

    def test_acepta_fecha_ingreso_muy_antigua(self):
        """Fecha de ingreso antigua (ej: 1997) no debe bloquear la vinculación."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['fecha_ingreso'] = '1997-10-16'
        payload['salario_base'] = str(SMLMV_2025)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Fecha 1997 debe aceptarse. Errores: {ser.errors}')

    def test_rechaza_salario_menor_smlmv(self):
        """El salario inferior al SMLMV vigente debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['salario_base'] = str(SMLMV_2025 - Decimal('1'))  # 1 peso bajo el SMLMV
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('salario_base', ser.errors)

    def test_acepta_salario_exactamente_igual_a_smlmv(self):
        """Un salario exactamente igual al SMLMV debe ser aceptado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['salario_base'] = str(SMLMV_2025)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    # ── Corrección 2: Auxilio de transporte vs 2×SMLMV ─────────────────────

    def test_rechaza_subsidio_transporte_con_salario_mayor_2smlmv(self):
        """Si salario > 2×SMLMV y subsidio_transporte=True, debe rechazarse."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['salario_base'] = str(SMLMV_2025 * 3)  # 3 SMLMV → supera el tope
        payload['subsidio_transporte'] = True
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('subsidio_transporte', ser.errors)

    def test_acepta_subsidio_transporte_con_salario_dentro_del_tope(self):
        """Si salario <= 2×SMLMV y subsidio_transporte=True, debe aceptarse."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['salario_base'] = str(SMLMV_2025)  # 1 SMLMV → dentro del tope
        payload['subsidio_transporte'] = True
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    # ── Corrección 3: Exclusión mutua transporte / conectividad ────────────

    def test_rechaza_transporte_y_conectividad_simultaneos(self):
        """No se puede activar subsidio_transporte y auxilio_conectividad al mismo tiempo."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['subsidio_transporte'] = True
        payload['auxilio_conectividad'] = True
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('auxilio_conectividad', ser.errors)

    def test_acepta_solo_transporte_sin_conectividad(self):
        """subsidio_transporte=True con auxilio_conectividad=False es válido."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['subsidio_transporte'] = True
        payload['auxilio_conectividad'] = False
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    def test_acepta_solo_conectividad_sin_transporte(self):
        """auxilio_conectividad=True con subsidio_transporte=False es válido."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['subsidio_transporte'] = False
        payload['auxilio_conectividad'] = True
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    # ── Corrección 5: Seguridad social obligatoria ─────────────────────────

    def test_rechaza_sin_eps(self):
        """Payload sin eps_id debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        del payload['eps_id']
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('eps_id', ser.errors)

    def test_rechaza_sin_fondo_pension(self):
        """Payload sin fondo_pension_id debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        del payload['fondo_pension_id']
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('fondo_pension_id', ser.errors)

    def test_rechaza_sin_fondo_cesantias(self):
        """Payload sin fondo_cesantias_id debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        del payload['fondo_cesantias_id']
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('fondo_cesantias_id', ser.errors)

    def test_rechaza_sin_caja_compensacion(self):
        """Payload sin caja_compensacion_id debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        del payload['caja_compensacion_id']
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('caja_compensacion_id', ser.errors)

    def test_rechaza_sin_arl(self):
        """Payload sin arl_id debe ser rechazado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        del payload['arl_id']
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('arl_id', ser.errors)

    def test_rechaza_ss_id_inexistente_en_catalogo(self):
        """Un ID de EPS que no existe en el catálogo debe rechazarse."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        payload['eps_id'] = 999_999  # ID inexistente
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('eps_id', ser.errors)

    def test_empleado_queda_con_ss_correctas_tras_vincular(self):
        """El Empleado creado debe ter las entidades de SS asignadas."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')
        empleado = ser.save()
        self.assertEqual(empleado.eps_id,              self.ss['eps'].id)
        self.assertEqual(empleado.fondo_pension_id,    self.ss['afp'].id)
        self.assertEqual(empleado.fondo_cesantias_id,  self.ss['ces'].id)
        self.assertEqual(empleado.caja_compensacion_id, self.ss['caja'].id)
        self.assertEqual(empleado.arl_id,              self.ss['arl'].id)


# ===========================================================================
# TestCase 2: Tests de integración sobre el endpoint HTTP
# ===========================================================================

class TestVincularEmpleadoEndpoint(TestCase):
    """
    Prueba el endpoint POST /api/nomina/empleados/vincular/ con APIClient.

    El modelo Usuario usa email como campo de login (no username).
    """

    def setUp(self):
        self.client = APIClient()
        self.empresa = _crear_empresa(tag='API')
        self.user = _crear_usuario(self.empresa)
        self.client.force_authenticate(user=self.user)
        self.beneficiario = _crear_beneficiario(self.empresa)
        self.ss = _crear_ss_minima()
        self.params = _crear_parametros_anuales(self.empresa, anio=2025)

    # ── Bug #1 ───────────────────────────────────────────────────────────────

    def test_no_retorna_400_por_tipo_cc(self):
        """
        Bug #1 corregido: 'centro_costo_codigo' (string) en lugar de
        'centro_costo' (IntegerField) no debe provocar 400.
        """
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        response = self.client.post('/api/nomina/empleados/vincular/', data=payload, format='json')
        self.assertNotEqual(response.status_code, 400,
                             msg=f'Sigue retornando 400: {getattr(response, "data", "")}')

    # ── Bug #2 ───────────────────────────────────────────────────────────────

    def test_no_retorna_500_multiple_objects(self):
        """Bug #2 corregido: no debe retornar 500 por MultipleObjectsReturned."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        response = self.client.post('/api/nomina/empleados/vincular/', data=payload, format='json')
        self.assertNotEqual(response.status_code, 500,
                             msg='Retornó 500 (posible MultipleObjectsReturned)')

    # ── Flujo happy-path ─────────────────────────────────────────────────────

    def test_retorna_201_con_datos_empleado(self):
        """El endpoint debe retornar 201 con los datos del Empleado creado."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        response = self.client.post('/api/nomina/empleados/vincular/', data=payload, format='json')
        self.assertEqual(response.status_code, 201,
                         msg=f'Respuesta {response.status_code}: {getattr(response, "data", "")}')
        self.assertIn('id', response.data)

    def test_empleado_persiste_en_bd(self):
        """Tras una vinculación exitosa el Empleado debe existir en la BD."""
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        response = self.client.post('/api/nomina/empleados/vincular/', data=payload, format='json')
        if response.status_code == 201:
            self.assertTrue(
                Empleado.objects.filter(beneficiario=self.beneficiario).exists(),
                'El Empleado no fue persistido en la BD',
            )

    def test_sin_autenticacion_retorna_401_o_403(self):
        """Sin autenticación el endpoint debe retornar 401 ó 403."""
        client_anon = APIClient()
        payload = _payload_base(self.beneficiario.id, ss=self.ss)
        response = client_anon.post('/api/nomina/empleados/vincular/', data=payload, format='json')
        self.assertIn(response.status_code, [401, 403],
                      msg=f'Esperado 401/403, obtenido {response.status_code}')


# ===========================================================================
# TestCase 3: Vinculación de Pasantes/Aprendices (Opción A)
# ===========================================================================

def _payload_pasante(beneficiario_id: int, arl_id: int, codigo: str = 'PAS-001') -> dict:
    """Payload para vincular un pasante — solo ARL, sin EPS/AFP/Cesantías/CCF."""
    return {
        'beneficiario_id': beneficiario_id,
        'codigo': codigo,
        'cargo': 'Practicante universitario',
        'fecha_ingreso': '2025-06-01',
        'salario_base': '711750',  # 50% SMLMV — apoyo de sostenimiento
        'tipo_contrato': 'pasante',
        'tipo_salario': 'ordinario',
        'clase_riesgo_arl': 'I',
        'area': '',
        'centro_costo_codigo': '',
        'arl_id': arl_id,
    }


class TestVincularPasante(TestCase):
    """
    Tests para la vinculación de Beneficiarios tipo APRENDIZ como pasantes.
    Verifica que:
    - APRENDIZ es aceptado (al igual que EMPLEADO)
    - Solo ARL es obligatoria para pasantes (PILA tipo K)
    - Salario puede ser inferior al SMLMV para pasantes
    - Empleados regulares siguen requiriendo toda la SS
    """

    def setUp(self):
        self.empresa = _crear_empresa(tag='PAS')
        self.ss = _crear_ss_minima()
        self.params = _crear_parametros_anuales(self.empresa, anio=2025)
        self.ctx = {'empresa_id': self.empresa.id}

    # ── Beneficiario tipo APRENDIZ puede vincularse ─────────────────────────

    def test_aprendiz_puede_vincularse_con_solo_arl(self):
        """Un beneficiario tipo APRENDIZ con solo ARL debe ser válido como pasante."""
        aprendiz = _crear_beneficiario(self.empresa, tipo='APRENDIZ')
        payload = _payload_pasante(aprendiz.id, arl_id=self.ss['arl'].id)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    def test_aprendiz_crea_empleado_correctamente(self):
        """save() debe crear un Empleado a partir de un APRENDIZ."""
        aprendiz = _crear_beneficiario(self.empresa, tipo='APRENDIZ')
        payload = _payload_pasante(aprendiz.id, arl_id=self.ss['arl'].id)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')
        empleado = ser.save()
        self.assertIsInstance(empleado, Empleado)
        self.assertEqual(empleado.beneficiario, aprendiz)
        self.assertEqual(empleado.tipo_contrato, 'pasante')
        self.assertEqual(empleado.arl_id, self.ss['arl'].id)
        self.assertIsNone(empleado.eps_id)
        self.assertIsNone(empleado.fondo_pension_id)
        self.assertIsNone(empleado.fondo_cesantias_id)
        self.assertIsNone(empleado.caja_compensacion_id)

    def test_empleado_tipo_empleado_tambien_puede_ser_pasante(self):
        """Un beneficiario tipo EMPLEADO también puede vincularse como pasante."""
        empleado_b = _crear_beneficiario(self.empresa, tipo='EMPLEADO')
        payload = _payload_pasante(empleado_b.id, arl_id=self.ss['arl'].id, codigo='PAS-002')
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Errores: {ser.errors}')

    # ── Pasante NO requiere SS completa ─────────────────────────────────────

    def test_pasante_sin_eps_es_valido(self):
        """Pasante sin eps_id debe ser aceptado."""
        aprendiz = _crear_beneficiario(self.empresa, tipo='APRENDIZ')
        payload = _payload_pasante(aprendiz.id, arl_id=self.ss['arl'].id)
        # Asegurar que no hay eps_id
        payload.pop('eps_id', None)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Pasante sin EPS debe aceptarse. Errores: {ser.errors}')

    def test_pasante_sin_arl_es_rechazado(self):
        """Pasante sin arl_id debe ser rechazado — ARL siempre es obligatoria."""
        aprendiz = _crear_beneficiario(self.empresa, tipo='APRENDIZ')
        payload = _payload_pasante(aprendiz.id, arl_id=self.ss['arl'].id)
        del payload['arl_id']
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid(), 'Pasante sin ARL debe ser rechazado')
        self.assertIn('arl_id', ser.errors)

    # ── Pasante puede tener salario inferior a SMLMV ───────────────────────

    def test_pasante_salario_inferior_smlmv_aceptado(self):
        """El apoyo de sostenimiento puede ser 50% o 75% del SMLMV."""
        aprendiz = _crear_beneficiario(self.empresa, tipo='APRENDIZ')
        payload = _payload_pasante(aprendiz.id, arl_id=self.ss['arl'].id)
        payload['salario_base'] = str(SMLMV_2025 * Decimal('0.50'))  # 50% SMLMV
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertTrue(ser.is_valid(), msg=f'Pasante con 50% SMLMV debe aceptarse. Errores: {ser.errors}')

    # ── Empleado regular SIGUE requiriendo SS completa ──────────────────────

    def test_empleado_regular_sin_eps_sigue_rechazado(self):
        """Un empleado con tipo_contrato regular sin EPS debe ser rechazado."""
        empleado_b = _crear_beneficiario(self.empresa, tipo='EMPLEADO')
        payload = _payload_base(empleado_b.id, ss=self.ss)
        payload['eps_id'] = None  # Quitar EPS
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid(), 'Empleado regular sin EPS debe ser rechazado')
        self.assertIn('eps_id', ser.errors)

    def test_empleado_regular_salario_inferior_smlmv_rechazado(self):
        """Para empleados regulares, el salario < SMLMV sigue siendo rechazado."""
        empleado_b = _crear_beneficiario(self.empresa, tipo='EMPLEADO')
        payload = _payload_base(empleado_b.id, ss=self.ss)
        payload['salario_base'] = str(SMLMV_2025 - Decimal('1'))
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid())
        self.assertIn('salario_base', ser.errors)

    # ── Tipo TERCERO sigue rechazado ────────────────────────────────────────

    def test_tercero_sigue_rechazado_como_pasante(self):
        """TERCERO no puede vincularse a nómina ni siquiera como pasante."""
        tercero = _crear_beneficiario(self.empresa, tipo='TERCERO')
        payload = _payload_pasante(tercero.id, arl_id=self.ss['arl'].id)
        ser = EmpleadoVincularSerializer(data=payload, context=self.ctx)
        self.assertFalse(ser.is_valid(), 'TERCERO no debe vincularse ni como pasante')
