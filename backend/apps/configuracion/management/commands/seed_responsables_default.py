"""
Carga la matriz por defecto de firmantes para una empresa.
Ver ANALISIS_RESPONSABLES_SISTEMA.md §8.

Uso:
    python manage.py seed_responsables_default --empresa-id 1
    python manage.py seed_responsables_default --empresa-id 1 --force
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


# (tipo_responsable, tipo_documento, rol, orden)
DEFAULTS_FIRMANTES = [
    # --- Presupuestal ---
    ('JEFE_PRESUPUESTO',     'CDP', 'ELABORO', 0),
    ('ORDENADOR_GASTO',      'CDP', 'APROBO',  1),
    ('JEFE_PRESUPUESTO',     'RP',  'ELABORO', 0),
    ('ORDENADOR_GASTO',      'RP',  'APROBO',  1),
    ('CONTADOR',             'OP',  'ELABORO', 0),
    ('ORDENADOR_GASTO',      'OP',  'APROBO',  1),
    ('TESORERO',             'PP',  'ELABORO', 0),
    ('CONTADOR',             'PP',  'REVISO',  1),
    ('ORDENADOR_GASTO',      'PP',  'APROBO',  2),
    # --- Contabilidad ---
    ('CONTADOR',             'COMPROBANTE_EGRESO', 'ELABORO', 0),
    ('TESORERO',             'COMPROBANTE_EGRESO', 'REVISO',  1),
    ('ORDENADOR_GASTO',      'COMPROBANTE_EGRESO', 'APROBO',  2),
    ('CONTADOR',             'COMPROBANTE_PILA',   'ELABORO', 0),
    ('TESORERO',             'COMPROBANTE_PILA',   'APROBO',  1),
    ('CONTADOR',             'ESTADO_FINANCIERO',  'FIRMO',   0),
    ('REPRESENTANTE_LEGAL',  'ESTADO_FINANCIERO',  'FIRMO',   1),
    ('REVISOR_FISCAL',       'ESTADO_FINANCIERO',  'FIRMO',   2),
    ('CONTADOR',             'INFORME_SSPD',       'FIRMO',   0),
    ('REPRESENTANTE_LEGAL',  'INFORME_SSPD',       'FIRMO',   1),
    # --- Nómina ---
    ('JEFE_NOMINA',          'COLILLA_NOMINA',      'ELABORO', 0),
    ('CONTADOR',             'COLILLA_NOMINA',      'REVISO',  1),
    ('ORDENADOR_GASTO',      'LIQUIDACION_LABORAL', 'APROBO',  0),
    ('ORDENADOR_GASTO',      'PRIMA_CESANTIAS',     'APROBO',  0),
    ('REPRESENTANTE_LEGAL',  'NOMINA_DIAN',         'FIRMO',   0),
    # --- Contratación ---
    ('JEFE_JURIDICO',        'ESTUDIO_PREVIO',      'ELABORO', 0),
    ('ORDENADOR_GASTO',      'CONTRATO',            'FIRMO',   0),
    ('SUPERVISOR_CONTRATOS', 'ACTA_INICIO',         'FIRMO',   0),
    ('SUPERVISOR_CONTRATOS', 'INFORME_SUPERVISION', 'FIRMO',   0),
    ('SUPERVISOR_CONTRATOS', 'ACTA_LIQUIDACION_CTO','FIRMO',   0),
    ('REPRESENTANTE_LEGAL',  'ACTA_LIQUIDACION_CTO','FIRMO',   1),
    # --- Comercial / Deudores ---
    ('REPRESENTANTE_LEGAL',  'RESOLUCION_TARIFARIA','FIRMO',   0),
    ('JEFE_CARTERA',         'ACUERDO_PAGO',        'ELABORO', 0),
    ('REPRESENTANTE_LEGAL',  'ACUERDO_PAGO',        'FIRMO',   1),
]


class Command(BaseCommand):
    help = 'Carga la matriz por defecto de firmantes (documento × rol) para una empresa.'

    def add_arguments(self, parser):
        parser.add_argument('--empresa-id', type=int, required=True,
                            help='ID de la empresa donde cargar los defaults.')
        parser.add_argument('--force', action='store_true',
                            help='Sobrescribir asignaciones existentes (no recomendado).')

    def handle(self, *args, **opts):
        from apps.comun.models import Empresa
        from apps.configuracion.models import (
            ResponsableSistema, ResponsableRolDocumento,
        )

        empresa_id = opts['empresa_id']
        force = opts['force']

        try:
            empresa = Empresa.objects.get(pk=empresa_id)
        except Empresa.DoesNotExist:
            raise CommandError(f'Empresa {empresa_id} no existe')

        creados_resp = 0
        creados_rol = 0
        omitidos = 0

        with transaction.atomic():
            for tipo_resp, tipo_doc, rol, orden in DEFAULTS_FIRMANTES:
                resp = (ResponsableSistema.objects
                        .filter(empresa=empresa,
                                tipo_responsable=tipo_resp,
                                es_activo=True)
                        .first())
                if not resp:
                    # Crear placeholder con nombre_manual genérico para que la
                    # entidad lo edite. Cumple constraint persona obligatoria.
                    resp = ResponsableSistema.objects.create(
                        empresa=empresa,
                        tipo_responsable=tipo_resp,
                        nombre_manual=f'Por configurar — {tipo_resp}',
                        cargo_manual='Por configurar',
                    )
                    creados_resp += 1

                exists = ResponsableRolDocumento.objects.filter(
                    responsable=resp, tipo_documento=tipo_doc, rol=rol,
                ).exists()
                if exists and not force:
                    omitidos += 1
                    continue
                if exists and force:
                    ResponsableRolDocumento.objects.filter(
                        responsable=resp, tipo_documento=tipo_doc, rol=rol,
                    ).delete()
                ResponsableRolDocumento.objects.create(
                    responsable=resp, tipo_documento=tipo_doc,
                    rol=rol, orden=orden,
                )
                creados_rol += 1

        self.stdout.write(self.style.SUCCESS(
            f'OK — empresa={empresa_id} | responsables nuevos={creados_resp} | '
            f'roles nuevos={creados_rol} | omitidos (ya existían)={omitidos}'
        ))
