"""
Script para migrar fecha_nacimiento de empleados existentes

Este script actualiza el campo fecha_nacimiento de los beneficiarios
de empleados existentes. Úsalo para:
1. Poner una fecha por defecto a empleados que no tengan fecha
2. O dejar NULL si realmente no se conoce la fecha

Uso:
    python manage.py runscript migrar_fecha_nacimiento_empleados [--fecha-defecto YYYY-MM-DD] [--mantener-null]
"""

from django.db import transaction
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.beneficiarios.models import Beneficiario


def migrar_fecha_nacimiento(fecha_defecto=None, mantener_null=False):
    """
    Migrar fecha_nacimiento de empleados existentes

    Args:
        fecha_defecto: Fecha en formato YYYY-MM-DD para asignar como default
                    Si es None, deja el valor NULL sin cambios
        mantener_null: Si es True, solo muestra estadísticas sin hacer cambios
    """
    # Buscar empleados cuyos beneficiarios no tengan fecha_nacimiento
    empleados_sin_fecha = Empleado.objects.select_related('beneficiario').filter(
        beneficiario__fecha_nacimiento__isnull=True
    )

    total = empleados_sin_fecha.count()

    print(f'\n{"="*60}')
    print(f'ESTADO: Migración de fecha_nacimiento de empleados')
    print(f'{"="*60}')
    print(f'')

    if mantener_null:
        print(f'⚠️  Modo MANTENER NULL: Solo se mostrarán estadísticas')
        print(f'')
        print(f'Total de empleados SIN fecha_nacimiento: {total}')
        print(f'')
        print(f'Listado de empleados:')
        for emp in empleados_sin_fecha[:10]:
            benef = emp.beneficiario
            nombre = f'{benef.primer_nombre} {benef.segundo_nombre or ""}'.strip() if benef else "SIN BENEFICIARIO"
            print(f'  - Código: {emp.codigo} | Nombre: {nombre}')

        if total > 10:
            print(f'  ... y {total - 10} más empleados')
        print(f'\n{"="*60}')
        print(f'💡 Para actualizar las fechas, ejecuta sin la opción --mantener-null')
        print(f'   python manage.py runscript migrar_fecha_nacimiento_empleados --fecha-defecto 1990-01-01')
        print(f'')
        print(f'✅ Estadísticas completadas. No se realizaron cambios.')
        return

    if not fecha_defecto:
        print(f'❌ ERROR: Se requiere --fecha-defecto para hacer cambios')
        print(f'')
        print(f'Uso:')
        print(f'   python manage.py runscript migrar_fecha_nacimiento_empleados --fecha-defecto YYYY-MM-DD')
        print(f'')
        print(f'Ejemplos:')
        print(f'   --fecha-defecto 1990-01-01    # Usar 1 de enero de 1990 como default')
        print(f'   --fecha-defecto 1985-06-15    # Usar 15 de junio de 1985 (común para funcionarios)')
        print(f'')
        return

    # Actualizar los beneficiarios con la fecha por defecto
    with transaction.atomic():
        beneficiarios_actualizados = []
        for emp in empleados_sin_fecha:
            emp.beneficiario.fecha_nacimiento = fecha_defecto
            emp.beneficiario.save()
            beneficiarios_actualizados.append(emp)
            print(f'✓ Actualizado: {emp.codigo} - {emp.beneficiario.primer_nombre} {emp.beneficiario.segundo_nombre or ""} - Fecha: {fecha_defecto}')

        print(f'\n{"="*60}')
        print(f'✅ COMPLETADO: Se actualizaron {len(beneficiarios_actualizados)} empleados')
        print(f'{"="*60}')
        print(f'⚠️  IMPORTANTE: Esta acción solo debe ejecutarse una vez')
        print(f'   Para prevenir duplicados, recomiendo hacer backup de la base de datos')
        print(f'   antes de ejecutar este script en producción')


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(
        description='Migrar fecha_nacimiento de empleados existentes'
    )
    parser.add_argument(
        '--fecha-defecto',
        type=str,
        help='Fecha por defecto en formato YYYY-MM-DD (ej: 1990-01-01)'
    )
    parser.add_argument(
        '--mantener-null',
        action='store_true',
        help='Solo mostrar estadísticas sin hacer cambios (para ver cuántos empleados afectan)'
    )

    args = parser.parse_args()

    migrar_fecha_nacimiento(
        fecha_defecto=args.fecha_defecto,
        mantener_null=args.mantener_null
    )
