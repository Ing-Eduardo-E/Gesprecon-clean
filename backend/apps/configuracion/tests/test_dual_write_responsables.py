"""
Tests para Etapa E2 — doble escritura ResponsableDocumento → ResponsableSistema.
Ver ANALISIS_RESPONSABLES_SISTEMA.md (v2) §7.5 y §11.
"""
from django.test import TestCase, override_settings

from apps.comun.models import Empresa
from apps.configuracion.models import (
    ResponsableRolDocumento,
    ResponsableSistema,
)
from apps.presupuestal.infrastructure.models import ResponsableDocumento


def _crear_empresa(suffix: str) -> Empresa:
    h = abs(hash('e2-' + suffix)) % 100000
    return Empresa.objects.create(
        nombre=f'Empresa E2 {suffix}',
        nit=f'9{h:08d}-1',
        email=f'e2-{h}@test.local',
    )


@override_settings(DUAL_WRITE_RESPONSABLES=True)
class DualWriteSyncTests(TestCase):
    def setUp(self):
        self.empresa = _crear_empresa('A')

    # ---- create ----
    def test_crear_responsable_documento_crea_responsable_sistema(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='CONTADOR',
            nombre_manual='Pedro Pérez',
            cargo_manual='Contador Público',
            es_activo=True,
        )
        sis = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        self.assertEqual(sis.tipo_responsable, 'CONTADOR')
        self.assertEqual(sis.nombre_manual, 'Pedro Pérez')
        self.assertEqual(sis.cargo_manual, 'Contador Público')
        self.assertEqual(sis.tipo_vinculo, 'PLANTA')
        self.assertTrue(sis.es_activo)

    def test_mapping_supervisor_a_supervisor_contratos(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='SUPERVISOR',
            nombre_manual='Lucía Gómez',
        )
        sis = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        self.assertEqual(sis.tipo_responsable, 'SUPERVISOR_CONTRATOS')
        self.assertIn('SUPERVISOR', sis.observaciones)
        self.assertIn('SUPERVISOR_CONTRATOS', sis.observaciones)

    def test_mapping_gerente_a_representante_legal(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='GERENTE',
            nombre_manual='María Ruiz',
        )
        sis = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        self.assertEqual(sis.tipo_responsable, 'REPRESENTANTE_LEGAL')

    def test_mapping_ordenador_a_ordenador_gasto(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='ORDENADOR',
            nombre_manual='Carlos Soto',
        )
        sis = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        self.assertEqual(sis.tipo_responsable, 'ORDENADOR_GASTO')

    # ---- update ----
    def test_actualizar_responsable_documento_propaga_cambios(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='TESORERO',
            nombre_manual='Ana López',
        )
        sis_inicial = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        pk_inicial = sis_inicial.pk

        old.nombre_manual = 'Ana López Renombrada'
        old.cargo_manual = 'Tesorera General'
        old.es_activo = False
        old.save()

        sis_final = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        self.assertEqual(sis_final.pk, pk_inicial)  # Sin duplicados
        self.assertEqual(sis_final.nombre_manual, 'Ana López Renombrada')
        self.assertEqual(sis_final.cargo_manual, 'Tesorera General')
        self.assertFalse(sis_final.es_activo)

    def test_actualizar_no_genera_duplicados_aunque_se_llame_varias_veces(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='CONTADOR',
            nombre_manual='Test User',
        )
        for _ in range(3):
            old.save()
        self.assertEqual(
            ResponsableSistema.objects.filter(legacy_responsable_documento=old).count(),
            1,
        )

    # ---- roles documento×rol ----
    def test_sincroniza_roles_en_documentos(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='JEFE_PRESUPUESTO',
            nombre_manual='Roberto Vargas',
            rol_en_cdp='APROBO',
            rol_en_rp='APROBO',
            rol_en_obligacion='REVISO',
        )
        sis = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        roles = {r.tipo_documento: r.rol for r in sis.roles_documento.all()}
        self.assertEqual(roles, {'CDP': 'APROBO', 'RP': 'APROBO', 'OP': 'REVISO'})

    def test_actualizar_roles_reemplaza_no_acumula(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='CONTADOR',
            nombre_manual='Test',
            rol_en_cdp='APROBO',
            rol_en_rp='APROBO',
        )
        sis = ResponsableSistema.objects.get(legacy_responsable_documento=old)
        self.assertEqual(sis.roles_documento.count(), 2)

        old.rol_en_cdp = ''  # quitar uno
        old.rol_en_obligacion = 'REVISO'  # agregar otro
        old.save()

        sis.refresh_from_db()
        roles = {r.tipo_documento: r.rol for r in sis.roles_documento.all()}
        self.assertEqual(roles, {'RP': 'APROBO', 'OP': 'REVISO'})

    # ---- delete ----
    def test_borrar_responsable_documento_desactiva_sistema(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='CONTADOR',
            nombre_manual='Para borrar',
        )
        sis_pk = ResponsableSistema.objects.get(legacy_responsable_documento=old).pk
        old.delete()

        # No se borra (preserva auditoría) — solo se desactiva
        sis = ResponsableSistema.objects.get(pk=sis_pk)
        self.assertFalse(sis.es_activo)
        self.assertIsNone(sis.legacy_responsable_documento_id)

    # ---- feature flag ----
    @override_settings(DUAL_WRITE_RESPONSABLES=False)
    def test_feature_flag_off_no_sincroniza(self):
        old = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='CONTADOR',
            nombre_manual='Sin sync',
        )
        self.assertFalse(
            ResponsableSistema.objects.filter(legacy_responsable_documento=old).exists()
        )

    # ---- multi-tenant ----
    def test_sync_respeta_empresa_de_origen(self):
        empresa_b = _crear_empresa('B')
        old_a = ResponsableDocumento.objects.create(
            empresa=self.empresa,
            tipo_responsable='CONTADOR',
            nombre_manual='En A',
        )
        old_b = ResponsableDocumento.objects.create(
            empresa=empresa_b,
            tipo_responsable='CONTADOR',
            nombre_manual='En B',
        )
        sis_a = ResponsableSistema.objects.get(legacy_responsable_documento=old_a)
        sis_b = ResponsableSistema.objects.get(legacy_responsable_documento=old_b)
        self.assertEqual(sis_a.empresa_id, self.empresa.pk)
        self.assertEqual(sis_b.empresa_id, empresa_b.pk)
