import os
import django
import sys

# Añadir el directorio raíz al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.comun.models import CatalogoEntidad
from apps.nomina.infrastructure.models import ParametrosNominaAnuales

def seed_data():
    print("Sembrando Catálogo de Entidades...")
    
    entidades = [
        # EPS
        ('EPS', 'SURA', 'EPS010', '800000000-1'),
        ('EPS', 'SANITAS', 'EPS005', '800000000-2'),
        ('EPS', 'SALUD TOTAL', 'EPS002', '800000000-3'),
        ('EPS', 'NUEVA EPS', 'EPS037', '800000000-4'),
        
        # Fondos de Pensión
        ('PENSION', 'PORVENIR', '230301', '800000000-5'),
        ('PENSION', 'PROTECCION', '230201', '800000000-6'),
        ('PENSION', 'COLPENSIONES', '25-14', '800000000-7'),
        
        # Fondos de Cesantías
        ('CESANTIAS', 'PORVENIR CESANTIAS', '230301', '800000000-5'),
        ('CESANTIAS', 'PROTECCION CESANTIAS', '230201', '800000000-6'),
        ('CESANTIAS', 'FNA', 'FNA', '800000000-8'),
        
        # Cajas de Compensación
        ('CAJA', 'COMPENSAR', 'CCF03', '800000000-9'),
        ('CAJA', 'COLSUBSIDIO', 'CCF04', '800000000-10'),
        ('CAJA', 'COMFAMA', 'CCF01', '800000000-11'),
        
        # ARL
        ('ARL', 'ARL SURA', '14-23', '800000000-12'),
        ('ARL', 'POSITIVA', '14-28', '800000000-13'),
        
        # Bancos
        ('BANCO', 'BANCO DE BOGOTA', '001', '800000000-14'),
        ('BANCO', 'BANCOLOMBIA', '007', '800000000-15'),
        ('BANCO', 'DAVIVIENDA', '051', '800000000-16'),
        ('BANCO', 'BBVA', '013', '800000000-17'),
    ]
    
    for tipo, nombre, codigo, nit in entidades:
        obj, created = CatalogoEntidad.objects.get_or_create(
            tipo=tipo,
            nombre=nombre,
            defaults={'codigo_pila': codigo, 'nit': nit}
        )
        if created:
            print(f"Creado: {nombre} ({tipo})")

    print("\nSembrando Parámetros Nómina 2025...")
    ParametrosNominaAnuales.objects.get_or_create(
        anio=2025,
        defaults={
            'smmlv': 1423500,
            'auxilio_transporte': 200000,
            'uvt': 49799,
            'tope_ibc_smlmv': 25,
            'minimo_ibc_smlmv': 1
        }
    )
    print("Parámetros 2025 listos.")

if __name__ == "__main__":
    seed_data()
