"""
Comando Django para importar catálogos presupuestales CCPET/EICE desde CSV
"""
import csv
from pathlib import Path
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Importar catálogos presupuestales CCPET y EICE desde archivos CSV'

    def handle(self, *args, **options):
        BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
        self.stdout.write(self.style.WARNING('Iniciando importación de catálogos CCPET/EICE...'))

        # Importar catálogos presupuestales - MODELOS ACTUALIZADOS
        from apps.presupuestal.infrastructure.models.catalogos_presupuestales import (
            CatalogoCCPETIngresos,
            CatalogoCCPETGastos,
            CatalogoEICEIngresos,
            CatalogoEICEGastos
        )

        # 1. Ingresos CCPET (Anexo 1A - Territoriales)
        self.stdout.write('\n=== Importando CCPET Ingresos (Anexo 1A) ===')
        CatalogoCCPETIngresos.objects.all().delete()
        csv_path = BASE_DIR / 'data' / 'catalogos' / 'ccpet' / 'CCPET_Anexo_1A_Ingresos_Territoriales.csv'
        count = self.importar_csv(csv_path, CatalogoCCPETIngresos)
        self.stdout.write(self.style.SUCCESS(f'✅ Importados {count} registros'))

        # 2. Gastos CCPET (Anexo 2A - Territoriales)
        self.stdout.write('\n=== Importando CCPET Gastos (Anexo 2A) ===')
        CatalogoCCPETGastos.objects.all().delete()
        csv_path = BASE_DIR / 'data' / 'catalogos' / 'ccpet' / 'CCPET_Anexo_2A_Gastos_Territoriales.csv'
        count = self.importar_csv(csv_path, CatalogoCCPETGastos)
        self.stdout.write(self.style.SUCCESS(f'✅ Importados {count} registros'))

        # 3. Ingresos EICE (Anexo 1B)
        self.stdout.write('\n=== Importando EICE Ingresos (Anexo 1B) ===')
        CatalogoEICEIngresos.objects.all().delete()
        csv_path = BASE_DIR / 'data' / 'catalogos' / 'ccpet' / 'CCPET_Anexo_1B_Ingresos_EICE.csv'
        count = self.importar_csv(csv_path, CatalogoEICEIngresos)
        self.stdout.write(self.style.SUCCESS(f'✅ Importados {count} registros'))

        # 4. Gastos EICE (Anexo 2B)
        self.stdout.write('\n=== Importando EICE Gastos (Anexo 2B) ===')
        CatalogoEICEGastos.objects.all().delete()
        csv_path = BASE_DIR / 'data' / 'catalogos' / 'ccpet' / 'CCPET_Anexo_2B_Gastos_EICE.csv'
        count = self.importar_csv(csv_path, CatalogoEICEGastos)
        self.stdout.write(self.style.SUCCESS(f'✅ Importados {count} registros'))

        # Resumen
        total_ingresos_ccpet = CatalogoCCPETIngresos.objects.count()
        total_gastos_ccpet = CatalogoCCPETGastos.objects.count()
        total_ingresos_eice = CatalogoEICEIngresos.objects.count()
        total_gastos_eice = CatalogoEICEGastos.objects.count()
        total = total_ingresos_ccpet + total_gastos_ccpet + total_ingresos_eice + total_gastos_eice

        self.stdout.write('\n' + '='*80)
        self.stdout.write(self.style.SUCCESS('✅ IMPORTACIÓN COMPLETADA'))
        self.stdout.write('='*80)
        self.stdout.write(f'Ingresos CCPET: {total_ingresos_ccpet}')
        self.stdout.write(f'Gastos CCPET: {total_gastos_ccpet}')
        self.stdout.write(f'Ingresos EICE: {total_ingresos_eice}')
        self.stdout.write(f'Gastos EICE: {total_gastos_eice}')
        self.stdout.write(f'TOTAL: {total} registros')

    def importar_csv(self, csv_path, ModelClass):
        """Importar catálogo desde un CSV"""
        count = 0
        batch = []

        with open(csv_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)

            for row in reader:
                codigo_completo = row['Código Completo'].strip()
                nivel = int(row['Nivel'].strip())
                tipo = row['Tipo'].strip()
                nombre_cuenta = row['Nombre de la Cuenta'].strip()

                catalogo = ModelClass(
                    codigo_completo=codigo_completo,
                    nivel=nivel,
                    tipo=tipo,
                    nombre_cuenta=nombre_cuenta
                )

                batch.append(catalogo)
                count += 1

                # Guardar en lotes de 500
                if len(batch) >= 500:
                    ModelClass.objects.bulk_create(batch, ignore_conflicts=True)
                    batch = []
                    self.stdout.write(f'  Procesados {count} registros...', ending='\r')

            # Guardar registros restantes
            if batch:
                ModelClass.objects.bulk_create(batch, ignore_conflicts=True)

        return count
