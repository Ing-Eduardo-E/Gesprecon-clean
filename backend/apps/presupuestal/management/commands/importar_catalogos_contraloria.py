"""
Management command para importar catálogos de contraloría desde archivos CSV.
Importa los prefijos de contraloría para INGRESOS y GASTOS.

Uso:
    python manage.py importar_catalogos_contraloria
"""
import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.presupuestal.infrastructure.models import CatalogoContraloria, TipoPresupuestoContraloria


class Command(BaseCommand):
    help = 'Importa catálogos de contraloría desde archivos CSV'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('Iniciando importación de catálogos de contraloría...'))
        
        # Obtener ruta base del proyecto
        BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
        base_path = BASE_DIR / 'data' / 'catalogos'
        ingresos_csv = base_path / 'ContraloriaIngresos.csv'
        gastos_csv = base_path / 'ContraloriaGastos.csv'
        
        # Verificar que los archivos existan
        if not ingresos_csv.exists():
            self.stdout.write(self.style.ERROR(f'No se encuentra el archivo: {ingresos_csv}'))
            return
        
        if not gastos_csv.exists():
            self.stdout.write(self.style.ERROR(f'No se encuentra el archivo: {gastos_csv}'))
            return
        
        try:
            with transaction.atomic():
                # Limpiar datos existentes
                CatalogoContraloria.objects.all().delete()
                self.stdout.write(self.style.WARNING('Tabla limpiada'))
                
                # Importar ingresos
                ingresos_count = self._importar_archivo(
                    ingresos_csv,
                    TipoPresupuestoContraloria.INGRESO
                )
                
                # Importar gastos
                gastos_count = self._importar_archivo(
                    gastos_csv,
                    TipoPresupuestoContraloria.GASTO
                )
                
                total = ingresos_count + gastos_count
                
                self.stdout.write(self.style.SUCCESS(f'\n✓ Importación completada exitosamente!'))
                self.stdout.write(self.style.SUCCESS(f'  - Ingresos: {ingresos_count} registros'))
                self.stdout.write(self.style.SUCCESS(f'  - Gastos: {gastos_count} registros'))
                self.stdout.write(self.style.SUCCESS(f'  - TOTAL: {total} registros'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error durante la importación: {str(e)}'))
            raise
    
    def _importar_archivo(self, filepath, tipo_presupuesto):
        """Importa un archivo CSV específico"""
        count = 0
        
        # Intentar diferentes codificaciones
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        file_content = None
        
        for encoding in encodings:
            try:
                with open(filepath, 'r', encoding=encoding) as file:
                    file_content = file.read()
                break
            except UnicodeDecodeError:
                continue
        
        if file_content is None:
            raise Exception(f'No se pudo leer el archivo {filepath} con ninguna codificación')
        
        # Procesar el contenido
        from io import StringIO
        reader = csv.DictReader(StringIO(file_content))
        
        for row in reader:
            codigo = row['CODIGO CUENTA'].strip()
            nombre_key = 'NOMBRE DE LA CUENTA DE INGRESOS' if tipo_presupuesto == TipoPresupuestoContraloria.INGRESO else 'NOMBRE DE LA CUENTA DE GASTOS'
            nombre = row[nombre_key].strip()
            
            # Limpiar caracteres especiales del nombre
            nombre = self._limpiar_texto(nombre)
            
            # Crear el registro
            CatalogoContraloria.objects.create(
                codigo=codigo,
                nombre=nombre,
                tipo_presupuesto=tipo_presupuesto
            )
            
            count += 1
            
            # Mostrar progreso cada 10 registros
            if count % 10 == 0:
                tipo_text = 'INGRESOS' if tipo_presupuesto == TipoPresupuestoContraloria.INGRESO else 'GASTOS'
                self.stdout.write(f'  Procesando {tipo_text}: {count} registros...', ending='\r')
        
        tipo_text = 'INGRESOS' if tipo_presupuesto == TipoPresupuestoContraloria.INGRESO else 'GASTOS'
        self.stdout.write(f'  ✓ {tipo_text}: {count} registros importados')
        
        return count
    
    def _limpiar_texto(self, texto):
        """Limpia caracteres especiales y espacios innecesarios del texto"""
        # Remover caracteres especiales de viñetas y múltiples espacios
        texto = texto.replace('�', '').replace('  ', ' ')
        # Remover espacios al inicio y final
        texto = texto.strip()
        return texto
