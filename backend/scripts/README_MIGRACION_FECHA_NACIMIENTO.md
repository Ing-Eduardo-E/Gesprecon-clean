# Migración de Fecha de Nacimiento de Empleados

## Problema

Los empleados creados antes de agregar el campo `fecha_nacimiento` al modelo `Beneficiario` tienen `NULL` en ese campo. Esto hace que el formulario de edición muestre el campo vacío.

## Solución

El script `migrar_fecha_nacimiento_empleados.py` permite actualizar las fechas de nacimiento de empleados existentes.

## Uso

### Paso 1: Verificar cuántos empleados están afectados

```bash
cd backend
python manage.py runscript migrar_fecha_nacimiento_empleados --mantener-null
```

Esto solo mostrará estadísticas sin hacer cambios en la base de datos.

### Paso 2: Hacer backup de la base de datos

```bash
pg_dump gesprecon_db > backup_antes_migracion.sql
# O usando el cliente de tu base de datos
```

### Paso 3: Ejecutar la migración

```bash
python manage.py runscript migrar_fecha_nacimiento_empleados --fecha-defecto YYYY-MM-DD
```

**Ejemplos de fechas por defecto:**

- Para poner fecha de inicio de contrato: `--fecha-defecto 2020-01-01` (común para funcionarios nuevos)
- Para dejar NULL: **No ejecutar el script con --mantener-null**

### Paso 4: Verificar los cambios

```bash
python manage.py shell -c "
from apps.beneficiarios.models import Beneficiario
from apps.nomina.infrastructure.models.empleados import Empleado

# Verificar que no queden empleados con fecha_nacimiento NULL
empleados_sin_fecha = Empleado.objects.select_related('beneficiario').filter(
    beneficiario__fecha_nacimiento__isnull=True
)
print(f'Empleados SIN fecha_nacimiento: {empleados_sin_fecha.count()}')
"
```

## Consideraciones

1. **Solo ejecutar una vez**: El script marca empleados como actualizados. Si lo ejecutas dos veces, se puede duplicar información.

2. **Backup siempre**: Antes de modificar datos en producción, siempre hacer un backup.

3. **Validar después de migrar**: Verificar que los empleados se puedan editar correctamente y que la fecha se guarde.

4. **Fecha por defecto**: Se recomienda usar una fecha razonable como `1990-01-01` o una fecha típica para el tipo de empleados que se migraron.

## Opciones Avanzadas

Si necesitas lógica más compleja, puedes modificar el script para:

- Leer fechas desde un CSV o Excel
- Usar diferentes fechas por defecto según el tipo de empleado
- Solicitar a los administradores que confirmen las fechas antes de migrar

## Rollback

Si hay algún problema con la migración, puedes restaurar el backup:

```bash
psql gesprecon_db < backup_antes_migracion.sql
# O usando pg_restore o el método correspondiente a tu base de datos
```
