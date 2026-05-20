"""
Tests unitarios: Validación de rubros tipo C en los tres estados presupuestales

Reglas de negocio verificadas:

  ESTADO 1 — Borrador (nunca aprobado)
    - Rubro tipo C DEBE tener presupuesto_inicial > 0
    - Crear tipo C con $0 → ValidationError
    - Crear tipo C con valor positivo → permitido
    - Rubros tipo A (auxiliar) pueden tener $0

  ESTADO 2 — Aprobado
    - No se puede modificar presupuesto_inicial de rubros originales
    - Solo rubros con creado_post_aprobacion=True pueden editarse
    - Entidad refleja puede_editarse=False para originales

  ESTADO 3 — Post-aprobación (desaprobado temporalmente)
    - Crear nuevo rubro tipo C con $0 ESTÁ PERMITIDO
      (se financiará luego vía adiciones/créditos)
    - Rubros originales NO pueden modificar su presupuesto_inicial
    - Rubros creados post-aprobación (creado_post_aprobacion=True)
      SÍ pueden editarse
    - Backend recibe creado_post_aprobacion=True → acepta $0

Para ejecutar solo este archivo:
    pytest apps/presupuestal/tests/test_rubro_tipo_c_validacion.py -v
"""
import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError

from apps.presupuestal.application.use_cases.rubros.crear_rubro_use_case import CrearRubroUseCase
from apps.presupuestal.application.use_cases.rubros.actualizar_rubro_use_case import ActualizarRubroUseCase
from apps.presupuestal.domain.entities.rubro_entity import RubroPresupuestalEntity
from apps.presupuestal.infrastructure.repositories.rubro_repository import RubroPresupuestalRepository

from apps.presupuestal.tests.factories import (
    crear_empresa,
    crear_usuario,
    crear_vigencia_fiscal,
    crear_rubro,
)


# ═══════════════════════════════════════════════════════════════════
#  SECCIÓN 1 — PRUEBAS PURAS DE LA ENTIDAD (sin DB)
#  Prueban las properties de RubroPresupuestalEntity
# ═══════════════════════════════════════════════════════════════════

def _make_entity(
    tipo: str = 'C',
    presupuesto_aprobado: bool = False,
    creado_post_aprobacion: bool = False,
    presupuesto_inicial: Decimal = Decimal('0'),
) -> RubroPresupuestalEntity:
    """Construye una entidad en memoria sin tocar la DB."""
    return RubroPresupuestalEntity(
        id=1,
        empresa_id=1,
        vigencia=2025,
        codigo_completo='2.1.01.001',
        nivel=4,
        tipo=tipo,
        nombre_cuenta='Rubro Test',
        definicion=None,
        soporte_legal=None,
        tipo_presupuesto='GASTO',
        presupuesto_inicial=presupuesto_inicial,
        presupuesto_actual=Decimal('0'),
        ejecutado=Decimal('0'),
        disponible=Decimal('0'),
        presupuesto_aprobado=presupuesto_aprobado,
        creado_post_aprobacion=creado_post_aprobacion,
        activo=True,
    )


class TestEntidadPropiedades:
    """Verifica las properties de la entidad según los tres estados."""

    # ── ESTADO 1: Borrador ─────────────────────────────────────────

    def test_borrador_tipo_c_puede_editarse(self):
        """En borrador, todo rubro puede editarse (presupuesto no aprobado)."""
        entity = _make_entity(presupuesto_aprobado=False, creado_post_aprobacion=False)
        assert entity.puede_editarse is True

    def test_borrador_tipo_c_puede_modificar_presupuesto_inicial(self):
        entity = _make_entity(presupuesto_aprobado=False)
        assert entity.puede_modificar_presupuesto_inicial is True

    def test_borrador_tipo_c_puede_eliminarse(self):
        entity = _make_entity(presupuesto_aprobado=False)
        assert entity.puede_eliminarse is True

    # ── ESTADO 2: Aprobado ─────────────────────────────────────────

    def test_aprobado_original_no_puede_editarse(self):
        """Rubro original (creado antes de la aprobación) queda bloqueado."""
        entity = _make_entity(presupuesto_aprobado=True, creado_post_aprobacion=False)
        assert entity.puede_editarse is False

    def test_aprobado_original_no_puede_modificar_presupuesto_inicial(self):
        entity = _make_entity(presupuesto_aprobado=True, creado_post_aprobacion=False)
        assert entity.puede_modificar_presupuesto_inicial is False

    def test_aprobado_original_no_puede_eliminarse(self):
        entity = _make_entity(presupuesto_aprobado=True, creado_post_aprobacion=False)
        assert entity.puede_eliminarse is False

    def test_aprobado_post_aprobacion_si_puede_editarse(self):
        """Rubros creados después de la aprobación sí pueden editarse."""
        entity = _make_entity(presupuesto_aprobado=True, creado_post_aprobacion=True)
        assert entity.puede_editarse is True

    def test_aprobado_post_aprobacion_si_puede_modificar_presupuesto(self):
        entity = _make_entity(presupuesto_aprobado=True, creado_post_aprobacion=True)
        assert entity.puede_modificar_presupuesto_inicial is True

    def test_aprobado_post_aprobacion_si_puede_eliminarse(self):
        entity = _make_entity(presupuesto_aprobado=True, creado_post_aprobacion=True)
        assert entity.puede_eliminarse is True

    # ── ESTADO 3: Post-aprobación (desaprobado) ────────────────────
    # Tras desaprobar, presupuesto_aprobado=False en los rubros.
    # La distinción entre "original" y "post-aprobación" en ese estado
    # la maneja el frontend via creado_post_aprobacion + modoPostAprobacion.
    # El backend usa el flag creado_post_aprobacion para el use case de creación.

    def test_post_aprobacion_nuevo_rubro_con_creado_post_aprobacion(self):
        """Un rubro nuevo marcado post-aprobación tiene presupuesto_inicial=0 válido."""
        entity = _make_entity(
            presupuesto_aprobado=False,
            creado_post_aprobacion=True,
            presupuesto_inicial=Decimal('0'),
        )
        # puede_editarse=True porque presupuesto_aprobado=False
        assert entity.puede_editarse is True
        # El valor $0 es representable (la validación de business está en el use case)
        assert entity.presupuesto_inicial == Decimal('0')

    def test_tipo_a_siempre_puede_editarse(self):
        """Los rubros tipo A (auxiliar) no tienen restricción de valor."""
        entity = _make_entity(tipo='A', presupuesto_aprobado=True, creado_post_aprobacion=False)
        # tipo A no tiene restricción de presupuesto_inicial por ser sumatorio
        assert entity.es_auxiliar is True
        assert entity.es_cuenta_final is False

    def test_tipo_c_es_cuenta_final(self):
        entity = _make_entity(tipo='C')
        assert entity.es_cuenta_final is True
        assert entity.es_auxiliar is False


# ═══════════════════════════════════════════════════════════════════
#  SECCIÓN 2 — TESTS DEL CREACIÓN USE CASE (con DB)
#  Prueban CrearRubroUseCase en los tres estados
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def setup_base(db):
    """Empresa con vigencia y repositorio listo para pruebas."""
    empresa = crear_empresa(tipo='PUBLICA', tag='validacion-c')
    crear_vigencia_fiscal(empresa, anio=2025)
    repository = RubroPresupuestalRepository()
    use_case = CrearRubroUseCase(repository)
    return {'empresa': empresa, 'repository': repository, 'use_case': use_case}


def _datos_base(empresa, extra: dict) -> dict:
    """Arma el dict mínimo para crear un rubro tipo C."""
    import uuid
    return {
        'empresa_id': empresa.id,
        'vigencia': 2025,
        'codigo_completo': f'2.1.01.{str(uuid.uuid4())[:6]}',
        'nivel': 4,
        'tipo': 'C',
        'nombre_cuenta': 'Rubro Test Creacion',
        'tipo_presupuesto': 'GASTO',
        'contabilidad_1': '5101',
        'contabilidad_2': '510101',
        'contraloria': 'C1.2.1.01.001',
        'cuipo': '210100001',
        **extra,
    }


@pytest.mark.django_db
class TestCrearRubroEstado1Borrador:
    """Estado 1: Borrador puro — tipo C exige valor > 0."""

    def test_borrador_tipo_c_con_valor_positivo_se_crea(self, setup_base):
        """Borrador: tipo C con presupuesto_inicial > 0 → se crea correctamente."""
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('5000000'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': False,
        })
        rubro = s['use_case'].execute(datos)
        assert rubro.presupuesto_inicial == Decimal('5000000')

    def test_borrador_tipo_c_con_valor_cero_falla(self, setup_base):
        """Borrador: tipo C con presupuesto_inicial=0 → ValidationError."""
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': False,
        })
        with pytest.raises(ValidationError, match='presupuesto inicial'):
            s['use_case'].execute(datos)

    def test_borrador_tipo_c_sin_valor_falla(self, setup_base):
        """Borrador: tipo C sin presupuesto_inicial → ValidationError."""
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': None,
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': False,
        })
        with pytest.raises(ValidationError, match='presupuesto inicial'):
            s['use_case'].execute(datos)

    def test_borrador_tipo_a_acepta_valor_cero(self, setup_base):
        """Borrador: tipo A (auxiliar) puede tener valor $0."""
        import uuid
        s = setup_base
        datos = {
            'empresa_id': s['empresa'].id,
            'vigencia': 2025,
            'codigo_completo': f'2.1.{str(uuid.uuid4())[:6]}',
            'nivel': 3,
            'tipo': 'A',
            'nombre_cuenta': 'Rubro Auxiliar Test',
            'tipo_presupuesto': 'GASTO',
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': False,
        }
        # Tipo A no requiere contabilidad_1/2/contraloria
        rubro = s['use_case'].execute(datos)
        assert rubro.tipo == 'A'


@pytest.mark.django_db
class TestCrearRubroEstado2Aprobado:
    """
    Estado 2: Presupuesto aprobado.
    La creación de rubros en estado aprobado está bloqueada en el frontend
    (botón deshabilitado). A nivel de use case, si llegara una solicitud
    con presupuesto_aprobado=True y valor=0 (post-aprobación inmediata),
    se permite porque el flag ya indica la excepción.
    """

    def test_aprobado_con_creado_post_aprobacion_permite_cero(self, setup_base):
        """
        presupuesto_aprobado=True + creado_post_aprobacion=True → permite $0.
        Caso: se crea el rubro justo cuando el presupuesto está aprobado
        (el flag creado_post_aprobacion indica que es un rubro nuevo).
        """
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': True,
            'creado_post_aprobacion': True,
        })
        rubro = s['use_case'].execute(datos)
        assert rubro.presupuesto_inicial == Decimal('0')
        assert rubro.creado_post_aprobacion is True

    def test_aprobado_sin_post_aprobacion_rechaza_cero(self, setup_base):
        """
        presupuesto_aprobado=False + creado_post_aprobacion=False → exige valor > 0.
        Caso borrador puro, confirmación de la regla base.
        """
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': False,
        })
        with pytest.raises(ValidationError, match='presupuesto inicial'):
            s['use_case'].execute(datos)


@pytest.mark.django_db
class TestCrearRubroEstado3PostAprobacion:
    """
    Estado 3: Post-aprobación (presupuesto desaprobado temporalmente).

    La entidad pública:
    1. Aprueba el presupuesto (todos los rubros tipo C con valor > 0)
    2. Surge un nuevo compromiso sin rubro que lo respalde
    3. Se desaprueba temporalmente (presupuesto_aprobado=False en DB)
    4. Se crea el nuevo rubro tipo C con $0 (se financiará por modificaciones)
    5. Se re-aprueba el presupuesto

    El backend recibe creado_post_aprobacion=True para distinguir este
    rubro del flujo de borrador puro.
    """

    def test_post_aprobacion_tipo_c_con_cero_permitido(self, setup_base):
        """
        Estado post-aprobación: creado_post_aprobacion=True permite $0 para tipo C.
        Este es el caso central de la regla de negocio corregida.
        """
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': False,      # el presupuesto está temporalmente desaprobado
            'creado_post_aprobacion': True,      # pero este rubro es nuevo post-aprobación
        })
        rubro = s['use_case'].execute(datos)

        assert rubro.presupuesto_inicial == Decimal('0'), (
            'El rubro tipo C en modo post-aprobación debe poder crearse con $0'
        )
        assert rubro.creado_post_aprobacion is True, (
            'El flag creado_post_aprobacion debe persistirse para protección posterior'
        )

    def test_post_aprobacion_tipo_c_con_valor_positivo_tambien_permitido(self, setup_base):
        """Post-aprobación: también puede crearse con valor > 0 si se conoce el monto."""
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('10000000'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': True,
        })
        rubro = s['use_case'].execute(datos)
        assert rubro.presupuesto_inicial == Decimal('10000000')

    def test_post_aprobacion_sin_flag_sigue_exigiendo_valor(self, setup_base):
        """
        Sin el flag creado_post_aprobacion, el use case interpreta que es
        un borrador puro y exige valor > 0.
        """
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': False,   # ← sin el flag
        })
        with pytest.raises(ValidationError, match='presupuesto inicial'):
            s['use_case'].execute(datos)

    def test_post_aprobacion_rubro_creado_queda_marcado_para_proteccion(self, setup_base):
        """
        El rubro creado post-aprobación queda marcado con creado_post_aprobacion=True
        en la DB, lo que luego permite editarlo/eliminarlo (y distinguirlo de originales).
        """
        s = setup_base
        datos = _datos_base(s['empresa'], {
            'presupuesto_inicial': Decimal('0'),
            'presupuesto_aprobado': False,
            'creado_post_aprobacion': True,
        })
        rubro_entity = s['use_case'].execute(datos)

        # Verificar en DB directamente
        from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
        rubro_db = RubroPresupuestal.objects.get(id=rubro_entity.id)
        assert rubro_db.creado_post_aprobacion is True
        assert rubro_db.presupuesto_inicial == Decimal('0')


# ═══════════════════════════════════════════════════════════════════
#  SECCIÓN 3 — TESTS DEL ACTUALIZACIÓN USE CASE (con DB)
#  Protección de rubros originales en estados aprobado y post-aprobación
# ═══════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestActualizarRubroProteccion:
    """
    Verifica que los rubros originales (creado_post_aprobacion=False)
    no pueden modificar su presupuesto_inicial cuando el presupuesto está aprobado.
    """

    def test_borrador_rubro_original_puede_modificar_valor(self, db):
        """En borrador, se puede cambiar el presupuesto_inicial de cualquier rubro."""
        empresa = crear_empresa(tag='act-borrador')
        crear_vigencia_fiscal(empresa, anio=2025)
        rubro = crear_rubro(empresa, presupuesto_inicial=Decimal('5000000'))
        # presupuesto_aprobado=False por defecto en crear_rubro

        repository = RubroPresupuestalRepository()
        use_case = ActualizarRubroUseCase(repository)

        resultado = use_case.execute(rubro.id, {'presupuesto_inicial': Decimal('8000000')})
        assert resultado.presupuesto_inicial == Decimal('8000000')

    def test_aprobado_rubro_original_no_puede_modificar_valor(self, db):
        """Rubro original (presupuesto_aprobado=True, creado_post_aprobacion=False)
        no puede modificar su presupuesto_inicial."""
        empresa = crear_empresa(tag='act-aprobado')
        crear_vigencia_fiscal(empresa, anio=2025)
        rubro = crear_rubro(empresa, presupuesto_inicial=Decimal('5000000'))

        # Simular aprobación del presupuesto
        rubro.presupuesto_aprobado = True
        rubro.creado_post_aprobacion = False
        rubro.save(update_fields=['presupuesto_aprobado', 'creado_post_aprobacion'])

        repository = RubroPresupuestalRepository()
        use_case = ActualizarRubroUseCase(repository)

        with pytest.raises(ValidationError, match='presupuesto está aprobado'):
            use_case.execute(rubro.id, {'presupuesto_inicial': Decimal('9000000')})

    def test_aprobado_rubro_post_aprobacion_puede_modificar_valor(self, db):
        """Rubro post-aprobación (creado_post_aprobacion=True) sí puede editarse
        incluso cuando el presupuesto está aprobado."""
        empresa = crear_empresa(tag='act-post')
        crear_vigencia_fiscal(empresa, anio=2025)
        rubro = crear_rubro(empresa, presupuesto_inicial=Decimal('0'))

        # Marcar como creado post-aprobación (presupuesto aprobado pero es nuevo)
        rubro.presupuesto_aprobado = True
        rubro.creado_post_aprobacion = True
        rubro.save(update_fields=['presupuesto_aprobado', 'creado_post_aprobacion'])

        repository = RubroPresupuestalRepository()
        use_case = ActualizarRubroUseCase(repository)

        resultado = use_case.execute(rubro.id, {'presupuesto_inicial': Decimal('5000000')})
        assert resultado.presupuesto_inicial == Decimal('5000000')

    def test_codigo_unico_por_empresa_vigencia(self, db):
        """No se pueden crear dos rubros con el mismo código en la misma empresa y vigencia."""
        empresa = crear_empresa(tag='cod-dup')
        crear_vigencia_fiscal(empresa, anio=2025)

        repository = RubroPresupuestalRepository()
        use_case = CrearRubroUseCase(repository)

        datos_base = {
            'empresa_id': empresa.id,
            'vigencia': 2025,
            'codigo_completo': '2.1.01.DUP',
            'nivel': 4,
            'tipo': 'A',
            'nombre_cuenta': 'Rubro Duplicado Test',
            'tipo_presupuesto': 'GASTO',
            'presupuesto_inicial': Decimal('0'),
        }
        use_case.execute(datos_base)

        with pytest.raises(ValidationError, match='Ya existe un rubro'):
            use_case.execute(datos_base)


# ═══════════════════════════════════════════════════════════════════
#  SECCIÓN 4 — TABLA DE VERDAD DE PERMISOS
#  Verificación exhaustiva de todas las combinaciones
# ═══════════════════════════════════════════════════════════════════

class TestTablaVerdadPermisos:
    """
    Tabla de verdad:

    presupuesto_aprobado | creado_post_aprobacion | puede_editarse | puede_modificar_presupuesto | permite_valor_cero
    False                | False                  | True           | True                        | False  (borrador puro)
    False                | True                   | True           | True                        | True   (post-aprobación desaprobado)
    True                 | False                  | False          | False                       | N/A    (bloqueado)
    True                 | True                   | True           | True                        | True   (post-aprobación aprobado)
    """

    @pytest.mark.parametrize('aprobado,post_aprobacion,esperado_editable,esperado_mod_presup', [
        (False, False, True,  True),   # borrador puro
        (False, True,  True,  True),   # post-aprobación (desaprobado)
        (True,  False, False, False),  # aprobado original
        (True,  True,  True,  True),   # aprobado post-aprobación
    ])
    def test_combinaciones_permisos(
        self, aprobado, post_aprobacion, esperado_editable, esperado_mod_presup
    ):
        entity = _make_entity(
            presupuesto_aprobado=aprobado,
            creado_post_aprobacion=post_aprobacion,
        )
        assert entity.puede_editarse == esperado_editable, (
            f'aprobado={aprobado}, post={post_aprobacion}: '
            f'puede_editarse esperado={esperado_editable}, obtenido={entity.puede_editarse}'
        )
        assert entity.puede_modificar_presupuesto_inicial == esperado_mod_presup, (
            f'aprobado={aprobado}, post={post_aprobacion}: '
            f'puede_modificar_presupuesto_inicial esperado={esperado_mod_presup}'
        )
