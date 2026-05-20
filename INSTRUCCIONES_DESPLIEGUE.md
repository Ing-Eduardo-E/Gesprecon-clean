# INSTRUCCIONES DE DESPLIEGUE
# Corrección Bug: Fecha de Expedición CDP

## Pre-Despliegue

### 1. Backup
```bash
# Crear backup de la base de datos
python manage.py dumpdata presupuestal.CertificadoDisponibilidadPresupuestal > backup_cdps_$(date +%Y%m%d).json
```

### 2. Verificar Tests
```bash
# Ejecutar tests existentes
python manage.py test apps.presupuestal.tests

# Ejecutar script de validación
cd backend
python tests/test_correccion_fecha_expedicion_cdp.py
```

## Despliegue

### 1. Aplicar Cambios
```bash
# Los cambios ya están en el código
# Solo se modificó: backend/apps/presupuestal/infrastructure/models/cdp/cdp_model.py
```

### 2. NO se requiere migración
```bash
# Verificar que no hay migraciones pendientes
python manage.py makemigrations --dry-run
# Debe mostrar: No changes detected
```

### 3. Reiniciar Servicios
```bash
# En desarrollo
python manage.py runserver

# En producción (Railway/Render)
git add .
git commit -m "fix: Preservar fecha_expedicion en CDPs importados al certificar"
git push origin main
```

## Post-Despliegue

### 1. Verificación Funcional
- Importar archivo CDP de prueba con fechas históricas
- Certificar los CDPs importados
- Verificar que las fechas se mantienen

### 2. Monitoreo
```bash
# Revisar logs para errores
tail -f logs/django.log

# Verificar CDPs recientes
python manage.py shell
>>> from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal
>>> cdps = CertificadoDisponibilidadPresupuestal.objects.order_by("-created_at")[:10]
>>> for cdp in cdps:
...     print(f"{cdp.numero_cdp}: Exp={cdp.fecha_expedicion} Estado={cdp.estado}")
```

### 3. Comunicación
- Notificar al equipo de operaciones
- Actualizar documentación de usuario
- Informar a los usuarios de la corrección

## Rollback (Si es necesario)

```bash
# Restaurar versión anterior
git revert HEAD
git push origin main

# O restaurar archivo específico
git checkout HEAD~1 -- backend/apps/presupuestal/infrastructure/models/cdp/cdp_model.py
git commit -m "revert: Rollback corrección fecha_expedicion"
git push origin main
```

## Contacto en Caso de Problemas

- Desarrollador: Arquitecto de Soluciones
- Urgencia: Contactar a DevOps
- Documentación: CORRECCION_FECHA_EXPEDICION_CDP.md
