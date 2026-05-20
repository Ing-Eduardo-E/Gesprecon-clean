"""
Tests para ResponsableSistema, ResponsableRolDocumento y AsignacionResponsableDocumento.
Ver ANALISIS_RESPONSABLES_SISTEMA.md §11.
"""
from datetime import date, timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.comun.models import Empresa
from apps.configuracion.models import (
    AsignacionResponsableDocumento,
    ResponsableRolDocumento,
    ResponsableSistema,
    TipoResponsable,
    TipoVinculo,
)


def _crear_empresa(suffix: str = '') -> Empresa:
    h = abs(hash(suffix)) % 100000
    return Empresa.objects.create(
        nombre=f'Empresa Test {suffix}',
        nit=f'9{h:08d}-1',
        email=f'empresa-{h}@test.local',
    )


class ResponsableSistemaTests(TestCase):
    def setUp(self):
        self.empresa = _crear_empresa('A')

    def test_crear_minimo_con_nombre_manual_ok(self):
        r = ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.CONTADOR,
            nombre_manual='Juan Pérez',
        )
        self.assertEqual(r.nombre_completo, 'Juan Pérez')
        self.assertEqual(r.cargo, 'Contador')
        self.assertTrue(r.contrato_ops_vigente)  # No es OPS

    def test_clean_falla_sin_persona(self):
        with self.assertRaises(ValidationError):
            ResponsableSistema(
                empresa=self.empresa,
                tipo_responsable=TipoResponsable.CONTADOR,
            ).full_clean()

    def test_check_constraint_db_persona_obligatoria(self):
        # Bypass clean() para validar que el constraint de DB también atrapa
        with transaction.atomic(), self.assertRaises(IntegrityError):
            ResponsableSistema.objects.bulk_create([
                ResponsableSistema(
                    empresa=self.empresa,
                    tipo_responsable=TipoResponsable.OTRO,
                    nombre_manual='',
                )
            ])

    def test_ops_fechas_invertidas_falla(self):
        with self.assertRaises(ValidationError):
            ResponsableSistema(
                empresa=self.empresa,
                tipo_responsable=TipoResponsable.CONTADOR,
                tipo_vinculo=TipoVinculo.OPS,
                nombre_manual='Contadora OPS',
                fecha_inicio_ops=date(2026, 5, 1),
                fecha_fin_ops=date(2026, 4, 1),
            ).full_clean()

    def test_ops_vigente_dentro_de_rango(self):
        hoy = date.today()
        r = ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.CONTADOR,
            tipo_vinculo=TipoVinculo.OPS,
            nombre_manual='Contadora OPS',
            fecha_inicio_ops=hoy - timedelta(days=10),
            fecha_fin_ops=hoy + timedelta(days=10),
        )
        self.assertTrue(r.contrato_ops_vigente)

    def test_ops_vencido(self):
        hoy = date.today()
        r = ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.CONTADOR,
            tipo_vinculo=TipoVinculo.OPS,
            nombre_manual='Contadora OPS',
            fecha_inicio_ops=hoy - timedelta(days=30),
            fecha_fin_ops=hoy - timedelta(days=1),
        )
        self.assertFalse(r.contrato_ops_vigente)

    def test_manager_for_request_sin_user_falla(self):
        class FakeReq:
            user = None
        with self.assertRaises(PermissionDenied):
            list(ResponsableSistema.objects.for_request(FakeReq()))

    def test_manager_activos_de_filtra_empresa(self):
        empresa_b = _crear_empresa('B')
        ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.CONTADOR,
            nombre_manual='Contador A',
        )
        ResponsableSistema.objects.create(
            empresa=empresa_b,
            tipo_responsable=TipoResponsable.CONTADOR,
            nombre_manual='Contador B',
        )
        qs = ResponsableSistema.objects.activos_de(self.empresa)
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().nombre_manual, 'Contador A')


class ResponsableRolDocumentoTests(TestCase):
    def setUp(self):
        self.empresa = _crear_empresa('R')
        self.resp = ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.CONTADOR,
            nombre_manual='Pedro',
        )

    def test_unique_constraint_tripleta(self):
        ResponsableRolDocumento.objects.create(
            responsable=self.resp, tipo_documento='CDP', rol='APROBO',
        )
        with transaction.atomic(), self.assertRaises(IntegrityError):
            ResponsableRolDocumento.objects.create(
                responsable=self.resp, tipo_documento='CDP', rol='APROBO',
            )

    def test_mismo_responsable_misma_doc_diferente_rol_ok(self):
        ResponsableRolDocumento.objects.create(
            responsable=self.resp, tipo_documento='CDP', rol='ELABORO',
        )
        ResponsableRolDocumento.objects.create(
            responsable=self.resp, tipo_documento='CDP', rol='APROBO',
        )
        self.assertEqual(self.resp.roles_documento.count(), 2)

    def test_activos_de_filtra_por_tipo_documento(self):
        ResponsableRolDocumento.objects.create(
            responsable=self.resp, tipo_documento='CDP', rol='APROBO',
        )
        otro = ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.TESORERO,
            nombre_manual='Tesorero',
        )
        ResponsableRolDocumento.objects.create(
            responsable=otro, tipo_documento='PP', rol='ELABORO',
        )
        cdps = ResponsableSistema.objects.activos_de(self.empresa, tipo_documento='CDP')
        self.assertEqual(cdps.count(), 1)
        self.assertEqual(cdps.first().nombre_manual, 'Pedro')


class AsignacionResponsableDocumentoTests(TestCase):
    def setUp(self):
        self.empresa = _crear_empresa('S')
        self.resp = ResponsableSistema.objects.create(
            empresa=self.empresa,
            tipo_responsable=TipoResponsable.CONTADOR,
            nombre_manual='Pedro',
            cargo_manual='Contador Público',
        )

    def _crear_snapshot(self, **kwargs):
        defaults = dict(
            responsable=self.resp,
            modulo='PRESUPUESTAL',
            tipo_documento='CDP',
            documento_numero='CDP-001',
            rol='APROBO',
            empresa=self.empresa,
        )
        defaults.update(kwargs)
        return AsignacionResponsableDocumento.objects.crear_snapshot(**defaults)

    def test_crear_snapshot_calcula_hash(self):
        a = self._crear_snapshot()
        self.assertEqual(len(a.hash_integridad), 64)
        self.assertTrue(a.verificar_integridad())

    def test_save_dos_veces_falla(self):
        a = self._crear_snapshot()
        a.nombre = 'Otro nombre'
        with self.assertRaises(PermissionDenied):
            a.save()

    def test_delete_falla(self):
        a = self._crear_snapshot()
        with self.assertRaises(PermissionDenied):
            a.delete()

    def test_modificacion_de_campo_invalida_hash(self):
        a = self._crear_snapshot()
        # Bypass save: modificar directo en memoria
        a.nombre = 'Falsificado'
        self.assertFalse(a.verificar_integridad())

    def test_snapshot_captura_datos_aunque_responsable_cambie(self):
        a = self._crear_snapshot()
        # Cambiar el responsable original
        self.resp.nombre_manual = 'Pedro 2.0'
        self.resp.save()
        # El snapshot mantiene el dato original
        a.refresh_from_db()
        self.assertEqual(a.nombre, 'Pedro')
        self.assertTrue(a.verificar_integridad())

    def test_snapshot_sobrevive_borrado_responsable(self):
        a = self._crear_snapshot()
        self.resp.delete()
        a.refresh_from_db()
        self.assertIsNone(a.responsable_id)
        # Datos del snapshot preservados
        self.assertEqual(a.nombre, 'Pedro')
        self.assertTrue(a.verificar_integridad())
