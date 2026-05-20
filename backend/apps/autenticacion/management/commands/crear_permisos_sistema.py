"""
Comando para crear los permisos predefinidos del sistema GESPRECON
Permisos granulares por módulo
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.autenticacion.models.autenticacion.permiso import Permiso


class Command(BaseCommand):
    help = """
    Crea los permisos predefinidos del sistema GESPRECON.

    Módulos:
    - VIGENCIAS: Vigencias Fiscales
    - PRESUPUESTO: Gestión Presupuestal
    - CONTABLE: Contabilidad
    - COMERCIAL: Gestión Comercial
    - CONTRATACION: Contratación

    Este comando es idempotente - puede ejecutarse múltiples veces sin problemas.
    """

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('=' * 70)
        )
        self.stdout.write(
            self.style.SUCCESS('    GESPRECON - Creación de Permisos del Sistema')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 70)
        )

        with transaction.atomic():
            self._crear_permisos_vigencias()
            self._crear_permisos_presupuesto()
            self._crear_permisos_contable()
            self._crear_permisos_comercial()
            self._crear_permisos_contratacion()

        self._mostrar_resumen()

    def _crear_permisos_vigencias(self):
        """Crear permisos del módulo Vigencias Fiscales"""
        self.stdout.write("\n>> Creando permisos: VIGENCIAS FISCALES")

        permisos = [
            {
                'codigo': 'vigencias.ver_todas',
                'nombre': 'Ver Todas las Vigencias',
                'descripcion': 'Permite ver vigencias (abiertas, cerradas, futuras)',
                'modulo': 'VIGENCIAS'
            },
            {
                'codigo': 'vigencias.cambiar_contexto',
                'nombre': 'Cambiar Contexto de Vigencia',
                'descripcion': 'Permite cambiar entre vigencias para consultas',
                'modulo': 'VIGENCIAS'
            },
            {
                'codigo': 'vigencias.cerrar',
                'nombre': 'Cerrar Vigencia',
                'descripcion': 'Permite cerrar vigencias fiscales abiertas (acción administrativa crítica)',
                'modulo': 'VIGENCIAS'
            },
            {
                'codigo': 'vigencias.reabrir_rezago',
                'nombre': 'Reabrir Vigencia (Rezago)',
                'descripcion': 'Permite reabrir temporalmente vigencias cerradas para ajustes finales',
                'modulo': 'VIGENCIAS'
            },
        ]

        self._crear_permisos_batch(permisos)
        
        # Eliminar permisos obsoletos
        permisos_obsoletos = ['vigencias.crear_futura', 'vigencias.crear_historica', 'vigencias.activar_futura']
        for codigo in permisos_obsoletos:
            try:
                Permiso.objects.filter(codigo=codigo).delete()
                self.stdout.write(f"   {self.style.WARNING('[ELIMINADO]')} {codigo} (obsoleto)")
            except Exception:
                pass

    def _crear_permisos_presupuesto(self):
        """Crear permisos del módulo Presupuesto"""
        self.stdout.write("\n>> Creando permisos: PRESUPUESTO")

        permisos = [
            {
                'codigo': 'presupuesto.ver',
                'nombre': 'Ver Presupuesto',
                'descripcion': 'Permite consultar información presupuestal',
                'modulo': 'PRESUPUESTO'
            },
            {
                'codigo': 'presupuesto.crear',
                'nombre': 'Crear Presupuesto',
                'descripcion': 'Permite crear presupuesto inicial y vigencias futuras (Nov-Dic)',
                'modulo': 'PRESUPUESTO'
            },
            {
                'codigo': 'presupuesto.modificar',
                'nombre': 'Modificar Presupuesto',
                'descripcion': 'Permite realizar modificaciones presupuestales',
                'modulo': 'PRESUPUESTO'
            },
            {
                'codigo': 'presupuesto.aprobar',
                'nombre': 'Aprobar Modificaciones',
                'descripcion': 'Permite aprobar modificaciones presupuestales',
                'modulo': 'PRESUPUESTO'
            },
        ]

        self._crear_permisos_batch(permisos)

    def _crear_permisos_contable(self):
        """Crear permisos del módulo Contabilidad"""
        self.stdout.write("\n>> Creando permisos: CONTABLE")

        permisos = [
            {
                'codigo': 'contable.ver',
                'nombre': 'Ver Información Contable',
                'descripcion': 'Permite consultar información contable',
                'modulo': 'CONTABLE'
            },
            {
                'codigo': 'contable.registrar',
                'nombre': 'Registrar Movimientos',
                'descripcion': 'Permite registrar movimientos contables',
                'modulo': 'CONTABLE'
            },
            {
                'codigo': 'contable.revisar',
                'nombre': 'Revisar Contabilidad',
                'descripcion': 'Permite revisar y auditar registros contables',
                'modulo': 'CONTABLE'
            },
            {
                'codigo': 'contable.reportes',
                'nombre': 'Generar Reportes Contables',
                'descripcion': 'Permite generar reportes y estados financieros',
                'modulo': 'CONTABLE'
            },
        ]

        self._crear_permisos_batch(permisos)

    def _crear_permisos_comercial(self):
        """Crear permisos del módulo Comercial"""
        self.stdout.write("\n>> Creando permisos: COMERCIAL")

        permisos = [
            {
                'codigo': 'comercial.ver',
                'nombre': 'Ver Información Comercial',
                'descripcion': 'Permite consultar información comercial',
                'modulo': 'COMERCIAL'
            },
            {
                'codigo': 'comercial.facturar',
                'nombre': 'Facturar Servicios',
                'descripcion': 'Permite facturar servicios públicos',
                'modulo': 'COMERCIAL'
            },
            {
                'codigo': 'comercial.recaudar',
                'nombre': 'Gestionar Recaudos',
                'descripcion': 'Permite gestionar recaudo y aplicación de pagos',
                'modulo': 'COMERCIAL'
            },
            {
                'codigo': 'comercial.reportes',
                'nombre': 'Reportes Comerciales',
                'descripcion': 'Permite generar reportes comerciales',
                'modulo': 'COMERCIAL'
            },
        ]

        self._crear_permisos_batch(permisos)

    def _crear_permisos_contratacion(self):
        """Crear permisos del módulo Contratación"""
        self.stdout.write("\n>> Creando permisos: CONTRATACION")

        permisos = [
            {
                'codigo': 'contratacion.ver',
                'nombre': 'Ver Contratos',
                'descripcion': 'Permite consultar información de contratos',
                'modulo': 'CONTRATACION'
            },
            {
                'codigo': 'contratacion.crear',
                'nombre': 'Crear Contratos',
                'descripcion': 'Permite crear y gestionar contratos',
                'modulo': 'CONTRATACION'
            },
            {
                'codigo': 'contratacion.aprobar',
                'nombre': 'Aprobar Contratos',
                'descripcion': 'Permite aprobar contratos y modificaciones',
                'modulo': 'CONTRATACION'
            },
            {
                'codigo': 'contratacion.supervisar',
                'nombre': 'Supervisar Contratos',
                'descripcion': 'Permite supervisar ejecución de contratos',
                'modulo': 'CONTRATACION'
            },
        ]

        self._crear_permisos_batch(permisos)

    def _crear_permisos_batch(self, permisos_data):
        """Crear o actualizar un lote de permisos"""
        for permiso_data in permisos_data:
            permiso, created = Permiso.objects.update_or_create(
                codigo=permiso_data['codigo'],
                defaults={
                    'nombre': permiso_data['nombre'],
                    'descripcion': permiso_data['descripcion'],
                    'modulo': permiso_data['modulo'],
                    'es_sistema': True,
                    'activo': True
                }
            )

            status = self.style.SUCCESS("[CREADO]") if created else "[EXISTE]"
            self.stdout.write(f"   {status} {permiso.nombre}")

    def _mostrar_resumen(self):
        """Muestra resumen de permisos creados"""
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write("\n>> RESUMEN DEL SISTEMA DE PERMISOS:\n")

        total_permisos = Permiso.objects.count()
        permisos_sistema = Permiso.objects.filter(es_sistema=True).count()

        self.stdout.write(f"   Total de permisos: {total_permisos}")
        self.stdout.write(f"   Permisos del sistema: {permisos_sistema}\n")

        # Mostrar permisos por módulo
        modulos = Permiso.MODULOS
        for codigo_modulo, nombre_modulo in modulos:
            count = Permiso.objects.filter(modulo=codigo_modulo).count()
            if count > 0:
                self.stdout.write(f"\n   {nombre_modulo}: {count} permisos")
                permisos = Permiso.objects.filter(modulo=codigo_modulo).order_by('codigo')
                for permiso in permisos:
                    self.stdout.write(f"     • {permiso.codigo}")

        self.stdout.write(
            self.style.SUCCESS(
                f"\n{'=' * 70}"
                f"\n[ÉXITO] Sistema de permisos configurado correctamente."
                f"\n{'=' * 70}\n"
            )
        )
