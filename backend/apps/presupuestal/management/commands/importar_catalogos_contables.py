"""
Comando Django para importar catálogos contables CGN desde CSV
"""
import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class Command(BaseCommand):
    help = 'Importar catálogos contables CGN desde archivos CSV'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('Iniciando importación de catálogos contables CGN...'))

        # Limpiar tabla existente
        deleted_count = CatalogoContable.objects.all().delete()[0]
        self.stdout.write(f'Eliminados {deleted_count} registros anteriores')

        # Obtener ruta base del proyecto
        BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
        
        # Importar Entidades Públicas
        csv_publicas = str(BASE_DIR / 'data' / 'catalogos' / 'cgn' / 'CatalogoContable_EntidadesPublicas.csv')
        count_publicas = self.importar_csv(csv_publicas, 'PUBLICA')
        self.stdout.write(self.style.SUCCESS(f'OK Importadas {count_publicas} cuentas de Entidades Publicas'))

        # Importar EICE
        csv_eice = str(BASE_DIR / 'data' / 'catalogos' / 'cgn' / 'CatalogoContable_EICE.csv')
        count_eice = self.importar_csv(csv_eice, 'EICE')
        self.stdout.write(self.style.SUCCESS(f'OK Importadas {count_eice} cuentas de EICE'))

        total = count_publicas + count_eice
        self.stdout.write(self.style.SUCCESS(f'\nImportacion completada: {total} cuentas contables'))

    def importar_csv(self, csv_path, tipo_entidad):
        """Importar catálogos desde un CSV"""
        count = 0
        batch = []

        with open(csv_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)

            for row in reader:
                codigo = row['CÓDIGO'].strip()
                denominacion = row['DENOMINACIÓN'].strip()

                # Calcular nivel (número de dígitos en el código)
                nivel = len(codigo)

                # Extraer clase contable (primer dígito)
                clase = int(codigo[0]) if codigo else 1

                # Determinar naturaleza según clase
                # Clases 1,5,6,7,8 = DEBITO | Clases 2,3,4,9 = CREDITO
                naturaleza = 'DEBITO' if clase in [1, 5, 6, 7, 8] else 'CREDITO'

                catalogo = CatalogoContable(
                    codigo=codigo,
                    denominacion=denominacion,
                    tipo_entidad=tipo_entidad,
                    clase_contable=clase,
                    nivel=nivel,
                    naturaleza=naturaleza,
                    descripcion=denominacion
                )

                batch.append(catalogo)
                count += 1

                # Guardar en lotes de 500
                if len(batch) >= 500:
                    CatalogoContable.objects.bulk_create(batch, ignore_conflicts=True)
                    batch = []
                    self.stdout.write(f'  Procesados {count} registros...', ending='\r')

            # Guardar registros restantes
            if batch:
                CatalogoContable.objects.bulk_create(batch, ignore_conflicts=True)

        return count
