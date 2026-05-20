"""
Tests para apps.configuracion.firmantes_service — Etapa E3.
Verifica el switch de lectura ResponsableDocumento ↔ ResponsableSistema y el fallback.
"""
from django.test import TestCase, override_settings

from apps.comun.models import Empresa
from apps.configuracion.firmantes_service import obtener_firmantes
from apps.configuracion.models import ResponsableSistema, ResponsableRolDocumento
from apps.presupuestal.infrastructure.models import ResponsableDocumento


def _crear_empresa(suffix: str) -> Empresa:
    h = abs(hash('e3-' + suffix)) % 100000
    return Empresa.objects.create(
        nombre=f'Empresa E3 {suffix}',
        nit=f'9{h:08d}-1',
        email=f'e3-{h}@test.local',
        representante_legal='Juan Rep Legal',
    )


@override_settings(DUAL_WRITE_RESPONSABLES=False, READ_FROM_RESPONSABLES_SISTEMA=False)
class LecturaModeloViejoTests(TestCase):
    """Modo legacy: lee de ResponsableDocumento (con dual-write desactivado)."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.empresa = _crear_empresa('viejo')

    def test_devuelve_firmantes_del_modelo_viejo(self):
        ResponsableDocumento.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Pepe Contador', cargo_manual='Contador General',
            es_activo=True,
        )
        firmantes = obtener_firmantes(self.empresa)
        self.assertEqual(len(firmantes), 1)
        self.assertEqual(firmantes[0]['nombre'], 'Pepe Contador')
        self.assertEqual(firmantes[0]['cargo'], 'Contador General')

    def test_inactivos_excluidos(self):
        ResponsableDocumento.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Inactivo', es_activo=False,
        )
        firmantes = obtener_firmantes(self.empresa)
        # Cae a fallback porque no hay activos
        self.assertEqual(firmantes[0]['nombre'], 'Juan Rep Legal')

    def test_max_firmantes_respetado(self):
        for i in range(5):
            ResponsableDocumento.objects.create(
                empresa=self.empresa,
                tipo_responsable=['CONTADOR', 'TESORERO', 'JEFE_PRESUPUESTO', 'GERENTE', 'JEFE_NOMINA'][i],
                nombre_manual=f'Persona {i}',
                es_activo=True,
            )
        firmantes = obtener_firmantes(self.empresa, max_firmantes=2)
        self.assertEqual(len(firmantes), 2)

    def test_fallback_sin_responsables(self):
        firmantes = obtener_firmantes(self.empresa)
        self.assertEqual(len(firmantes), 2)
        self.assertEqual(firmantes[0]['nombre'], 'Juan Rep Legal')
        self.assertEqual(firmantes[1]['cargo'], 'Tesorero(a)')

    def test_fallback_sin_empresa(self):
        firmantes = obtener_firmantes(None)
        self.assertEqual(firmantes[0]['nombre'], 'REPRESENTANTE LEGAL')


@override_settings(DUAL_WRITE_RESPONSABLES=False, READ_FROM_RESPONSABLES_SISTEMA=True)
class LecturaModeloNuevoTests(TestCase):
    """Modo E3 activo: lee de ResponsableSistema."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.empresa = _crear_empresa('nuevo')

    def test_devuelve_firmantes_del_modelo_nuevo(self):
        ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Ana Nueva', cargo_manual='Contadora',
            es_activo=True,
        )
        firmantes = obtener_firmantes(self.empresa)
        self.assertEqual(len(firmantes), 1)
        self.assertEqual(firmantes[0]['nombre'], 'Ana Nueva')

    def test_filtra_por_tipo_documento(self):
        # Responsable A con rol en CDP
        a = ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='En CDP', es_activo=True,
        )
        ResponsableRolDocumento.objects.create(
            responsable=a, tipo_documento='CDP', rol='APROBO',
        )
        # Responsable B con rol en RP
        b = ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='TESORERO',
            nombre_manual='En RP', es_activo=True,
        )
        ResponsableRolDocumento.objects.create(
            responsable=b, tipo_documento='RP', rol='REVISO',
        )

        firmantes_cdp = obtener_firmantes(self.empresa, tipo_documento='CDP')
        nombres_cdp = {f['nombre'] for f in firmantes_cdp}
        self.assertIn('En CDP', nombres_cdp)
        self.assertNotIn('En RP', nombres_cdp)

    def test_inactivos_excluidos(self):
        ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Inactivo Nuevo', es_activo=False,
        )
        firmantes = obtener_firmantes(self.empresa)
        self.assertEqual(firmantes[0]['nombre'], 'Juan Rep Legal')

    def test_no_lee_de_modelo_viejo_aunque_exista(self):
        ResponsableDocumento.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Solo en viejo', es_activo=True,
        )
        firmantes = obtener_firmantes(self.empresa)
        # Como el flag está en True y no hay nada en el nuevo, cae a fallback.
        self.assertEqual(firmantes[0]['nombre'], 'Juan Rep Legal')

    def test_multi_tenant_aislado(self):
        otra = _crear_empresa('otra')
        ResponsableSistema.objects.create(
            empresa=otra, tipo_responsable='CONTADOR',
            nombre_manual='En otra empresa', es_activo=True,
        )
        firmantes = obtener_firmantes(self.empresa)
        # No debe haber leakage de la otra empresa
        nombres = {f['nombre'] for f in firmantes}
        self.assertNotIn('En otra empresa', nombres)


@override_settings(DUAL_WRITE_RESPONSABLES=False, READ_FROM_RESPONSABLES_SISTEMA=True)
class CacheInvalidationTests(TestCase):
    """E3.5 — el cache versionado se invalida al cambiar responsables."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.empresa = _crear_empresa('cache')

    def test_cache_devuelve_misma_lista_en_segunda_llamada(self):
        ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Cacheado', es_activo=True,
        )
        a = obtener_firmantes(self.empresa)
        b = obtener_firmantes(self.empresa)
        self.assertEqual(a, b)
        self.assertEqual(a[0]['nombre'], 'Cacheado')

    def test_signal_invalida_cache_al_crear_responsable(self):
        # Primera llamada: solo fallback
        a = obtener_firmantes(self.empresa)
        self.assertEqual(a[0]['nombre'], 'Juan Rep Legal')

        # Crear un nuevo responsable dispara post_save → incrementa versión
        ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Nuevo Después de Cache', es_activo=True,
        )

        b = obtener_firmantes(self.empresa)
        self.assertEqual(b[0]['nombre'], 'Nuevo Después de Cache')

    def test_signal_invalida_cache_al_modificar_responsable(self):
        r = ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='Original', es_activo=True,
        )
        a = obtener_firmantes(self.empresa)
        self.assertEqual(a[0]['nombre'], 'Original')

        r.nombre_manual = 'Modificado'
        r.save()

        b = obtener_firmantes(self.empresa)
        self.assertEqual(b[0]['nombre'], 'Modificado')

    def test_use_cache_false_evita_lectura_cacheada(self):
        ResponsableSistema.objects.create(
            empresa=self.empresa, tipo_responsable='CONTADOR',
            nombre_manual='V1', es_activo=True,
        )
        # Cachea V1
        obtener_firmantes(self.empresa)

        # Bypass directo a BD sin tocar cache
        from apps.configuracion.models import ResponsableSistema as RS
        RS.objects.filter(empresa=self.empresa).update(nombre_manual='V2')

        # Con cache: aún devuelve V1 (no se invalidó porque update() no dispara signals)
        cached = obtener_firmantes(self.empresa)
        self.assertEqual(cached[0]['nombre'], 'V1')

        # Sin cache: lee BD directo
        fresh = obtener_firmantes(self.empresa, use_cache=False)
        self.assertEqual(fresh[0]['nombre'], 'V2')

