# 🚀 PLAN DE DESPLIEGUE A PRODUCCIÓN - GESPRECON

**Versión:** 1.0  
**Fecha de Creación:** 19 de diciembre de 2025  
**Última Actualización:** 19 de diciembre de 2025

---

## 📋 TABLA DE CONTENIDOS

1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Contexto del Proyecto](#contexto-del-proyecto)
3. [Fase 1: Preparación y Validación](#fase-1-preparación-y-validación)
4. [Fase 2: Fusión (Merge)](#fase-2-fusión-merge)
5. [Fase 3: Despliegue Automatizado](#fase-3-despliegue-automatizado)
6. [Fase 4: Verificación Post-Despliegue](#fase-4-verificación-post-despliegue)
7. [Fase 5: Plan de Contingencia (Rollback)](#fase-5-plan-de-contingencia-rollback)
8. [Apéndices](#apéndices)

---

## 📊 RESUMEN EJECUTIVO

Este documento proporciona una guía operativa paso a paso para ejecutar un despliegue seguro y controlado de cambios desde la rama `develop` hacia la rama `master` (producción) en el proyecto Gesprecon.

### Cambios a Desplegar

**Desde develop hacia master:**
- 20 commits con cambios significativos
- Módulos afectados:
  - ✅ Módulo de Nómina completo con integración presupuestal
  - ✅ Módulos de OP (Órdenes de Pago) y Pagos
  - ✅ Correcciones críticas en manejo de fechas y timezone
  - ✅ Mejoras en navegación y paginación de CDPs
  - ✅ Scripts de mantenimiento y recálculo de saldos
  - ✅ Validaciones y correcciones en módulo de Ingresos
  - ✅ Contexto de empresa centralizado

### Plataformas de Despliegue
- **Backend:** Railway (auto-deploy desde `master`)
- **Frontend:** Vercel (auto-deploy desde `master`)
- **Base de Datos:** PostgreSQL en Railway

### Tiempo Estimado
- **Preparación y Validación:** 30-45 minutos
- **Fusión y Push:** 10-15 minutos
- **Despliegue Automático:** 10-20 minutos
- **Verificación Post-Despliegue:** 20-30 minutos
- **TOTAL ESTIMADO:** 70-110 minutos (1.2 - 1.8 horas)

---

## 🎯 CONTEXTO DEL PROYECTO

### Arquitectura del Proyecto

```
┌─────────────────┐         ┌─────────────────┐
│   GitHub Repo   │         │   GitHub Repo   │
│   Branch: master│◄────────┤  Branch: develop│
└────────┬────────┘         └─────────────────┘
         │                           │
         │ Auto-Deploy               │ Testing/Staging
         │                           │
    ┌────▼────────┐            ┌────▼────────┐
    │   Railway   │            │   Local/Dev │
    │  (Backend)  │            │ Environment │
    │  PostgreSQL │            └─────────────┘
    └────┬────────┘
         │
         │ API Calls
         │
    ┌────▼────────┐
    │   Vercel    │
    │  (Frontend) │
    └─────────────┘
```

### Modelo de Branching

**Git Flow Simplificado:**
- `master` → Producción (deployments automáticos)
- `develop` → Staging/Integración
- `feature/*` → Desarrollo de funcionalidades

### Estado Actual

```bash
# Verificar estado
git log --oneline master..develop --max-count=5
```

**Resultado esperado:** ~20 commits adelantados en develop

---

## 🔍 FASE 1: PREPARACIÓN Y VALIDACIÓN

### 1.1 Pre-requisitos del Sistema

**Verificar antes de comenzar:**

```bash
# 1. Verificar que estás en la rama develop
git branch --show-current
# Resultado esperado: develop

# 2. Asegurar que develop está actualizado
git fetch origin
git status
# Debe mostrar: "Your branch is up to date with 'origin/develop'"

# 3. Verificar que no hay cambios sin commitear
git status
# Debe mostrar: "nothing to commit, working tree clean"

# 4. Verificar conectividad a remote
git remote -v
# Debe mostrar: origin con URLs de GitHub
```

### 1.2 Revisión de Código (Code Review)

**Crear Pull Request para revisión formal:**

```bash
# Ir a GitHub y crear PR
# URL: https://github.com/Ing-Eduardo-E/Gesprecon/compare/master...develop
```

**Checklist de Revisión:**

- [ ] **Revisar todos los commits en develop**
  ```bash
  git log master..develop --oneline --graph --decorate
  ```

- [ ] **Verificar cambios en archivos críticos**
  ```bash
  # Ver archivos modificados
  git diff master..develop --name-status | more
  
  # Ver resumen de cambios
  git diff master..develop --stat
  ```

- [ ] **Revisar cambios en configuración**
  ```bash
  # Verificar settings.py
  git diff master..develop backend/config/settings.py
  
  # Verificar requirements.txt
  git diff master..develop backend/requirements.txt
  
  # Verificar package.json del frontend
  git diff master..develop frontend/package.json
  ```

- [ ] **Verificar migraciones de base de datos**
  ```bash
  # Listar migraciones nuevas
  git diff master..develop --name-status | Select-String "migration"
  ```

- [ ] **Documentación actualizada**
  - [ ] README.md refleja los nuevos cambios
  - [ ] Documentación de API actualizada
  - [ ] CHANGELOG o notas de versión preparadas

### 1.3 Ejecución de Tests

**Backend - Django Tests:**

```bash
# Navegar al backend
cd backend

# Activar entorno virtual (si aplica)
# .venv\Scripts\Activate.ps1

# Ejecutar todos los tests
python manage.py test

# Ejecutar tests específicos de módulos modificados
python manage.py test apps.nomina
python manage.py test apps.presupuestal
python manage.py test apps.comun

# Verificar que no hay errores
# Resultado esperado: "OK" o "Ran X tests in Y.YYYs"
```

**Scripts de Validación Específicos:**

```bash
# Test de validación de fechas
python test_validacion_fechas_completa.py

# Test de corrección de fechas CDP
python tests/test_correccion_fecha_expedicion_cdp.py

# Verificar estadísticas de CDP
python backend/debug_rp.py
```

**Frontend - Tests y Build:**

```bash
# Navegar al frontend
cd ../frontend

# Instalar dependencias (si hay cambios)
npm install

# Ejecutar tests (si existen)
# npm test

# Build de producción para verificar
npm run build

# Verificar que el build es exitoso
# Resultado esperado: "✓ built in XXXms"
```

### 1.4 Verificación de Variables de Entorno

**Backend - Railway:**

```bash
# Verificar archivo .env.example actualizado
cat backend/.env.example
```

**Variables críticas a verificar en Railway:**
- `DEBUG=False`
- `ENVIRONMENT=production`
- `SECRET_KEY` (generado y seguro)
- `DATABASE_URL` (auto-provisto)
- `ALLOWED_HOSTS` (incluye dominios de Railway)
- `CORS_ALLOWED_ORIGINS` (incluye dominio de Vercel)

**Frontend - Vercel:**

**Variables críticas a verificar en Vercel:**
- `VITE_API_URL` (apunta al backend de Railway en producción)
- `VITE_ENVIRONMENT=production`

### 1.5 Backup de Base de Datos (CRÍTICO)

**Crear backup antes de desplegar:**

```bash
# Opción 1: Desde Railway CLI
railway run python manage.py dumpdata > backup_pre_deploy_$(Get-Date -Format "yyyyMMdd_HHmmss").json

# Opción 2: Desde Railway Dashboard
# 1. Ir a Railway Dashboard → Tu Proyecto → PostgreSQL
# 2. Connect → Copiar DATABASE_URL
# 3. Usar pg_dump para crear backup
```

**⚠️ IMPORTANTE:** Guardar el archivo de backup en un lugar seguro antes de continuar.

### 1.6 Checklist Final de Preparación

**Antes de proceder a la fusión, confirmar:**

- [ ] ✅ Todos los tests pasan exitosamente
- [ ] ✅ Build de producción del frontend es exitoso
- [ ] ✅ Pull Request revisado y aprobado
- [ ] ✅ Backup de base de datos creado y guardado
- [ ] ✅ Variables de entorno verificadas en Railway y Vercel
- [ ] ✅ No hay conflictos pendientes con master
- [ ] ✅ Equipo notificado del despliegue inminente
- [ ] ✅ Ventana de mantenimiento comunicada (si aplica)

---

## 🔀 FASE 2: FUSIÓN (MERGE)

### 2.1 Preparación del Entorno Local

```bash
# 1. Asegurar que estás en la ubicación correcta
cd f:\Proyectos2025\Gesprecon

# 2. Confirmar rama actual
git branch --show-current
# Debe mostrar: develop

# 3. Actualizar todas las ramas
git fetch origin --prune

# 4. Ver el estado de las ramas
git branch -vv
```

### 2.2 Estrategia de Merge Recomendada

**🎯 Estrategia Seleccionada: `merge --no-ff`**

**Justificación:**
- ✅ **Preserva historial completo:** Mantiene todos los commits de develop visibles
- ✅ **Trazabilidad:** Facilita identificar qué cambios vinieron de cada feature
- ✅ **Rollback más fácil:** Permite revertir todo el merge con un solo comando
- ✅ **Visibilidad en gráficos:** Los merge commits son visibles en herramientas como GitHub
- ✅ **Best practice para producción:** Recomendado por la industria para releases

**Alternativa NO recomendada para este caso:**
- ❌ **`--squash`:** Perdería el historial detallado de 20 commits importantes
- ❌ **`--ff-only`:** No aplicable cuando hay divergencia entre ramas

### 2.3 Comandos de Fusión Paso a Paso

**PASO 1: Cambiar a la rama master**

```bash
# Cambiar a master
git checkout master

# Verificar que estás en master
git branch --show-current
# Resultado esperado: master

# Verificar estado
git status
# Debe mostrar: working tree clean
```

**PASO 2: Sincronizar master con remoto**

```bash
# Actualizar master local con los últimos cambios del remoto
git pull origin master --ff-only

# Verificar que está sincronizado
git status
# Debe mostrar: "Your branch is up to date with 'origin/master'"
```

**PASO 3: Verificar diferencias antes del merge**

```bash
# Ver resumen de lo que se va a fusionar
git log master..develop --oneline

# Ver estadísticas de cambios
git diff master..develop --stat

# Confirmar que no hay conflictos potenciales
git merge develop --no-commit --no-ff
git merge --abort  # Cancelar el merge de prueba
```

**PASO 4: Ejecutar el merge definitivo**

```bash
# Ejecutar merge con --no-ff
git merge develop --no-ff -m "chore: Release - Integrate develop into master

Includes:
- feat: Complete payroll module with budgetary integration
- feat: OP and Pagos modules with full integration
- fix: Critical timezone and date handling corrections
- feat: CDP pagination and navigation improvements
- feat: Centralized empresa_context module
- fix: Multiple bug fixes in Ingresos module
- chore: Maintenance scripts and deployment improvements

Commits: 20
Reviewed by: [Tu nombre]
Tested: All tests passing
Database backup: backup_pre_deploy_[fecha].json"
```

**⚠️ MANEJO DE CONFLICTOS (si ocurren):**

Si aparecen conflictos durante el merge:

```bash
# 1. Ver archivos en conflicto
git status

# 2. Resolver conflictos manualmente
# Abrir cada archivo y buscar marcadores <<<<<< ====== >>>>>>
code [archivo-en-conflicto]

# 3. Después de resolver, marcar como resuelto
git add [archivo-resuelto]

# 4. Verificar que todos los conflictos están resueltos
git status

# 5. Completar el merge
git commit

# 6. Si algo sale mal, abortar el merge
git merge --abort
```

**PASO 5: Verificación Post-Merge Local**

```bash
# Verificar el merge commit
git log -1 --stat

# Verificar que el HEAD apunta correctamente
git log --oneline --graph --decorate -10

# Confirmar integridad
git fsck
```

### 2.4 Push a Producción

**⚠️ ADVERTENCIA:** Este comando iniciará el despliegue automático en Railway y Vercel.

```bash
# ÚLTIMO CHECKPOINT: Confirmar que todo está listo
# - Tests pasados ✓
# - Backup creado ✓
# - Merge exitoso ✓
# - Equipo notificado ✓

# Push a master en remoto
git push origin master

# Verificar que el push fue exitoso
git status
# Debe mostrar: "Your branch is up to date with 'origin/master'"

# Confirmar en GitHub
# Ir a: https://github.com/Ing-Eduardo-E/Gesprecon/commits/master
```

### 2.5 Sincronización de Rama Develop

**Mantener develop sincronizado con master:**

```bash
# Volver a develop
git checkout develop

# Hacer fast-forward merge de master a develop
git merge master --ff-only

# Push de develop actualizado
git push origin develop
```

---

## 🚀 FASE 3: DESPLIEGUE AUTOMATIZADO

### 3.1 Flujo de Despliegue en Railway (Backend)

**Activación Automática:**

Inmediatamente después del `git push origin master`, Railway detecta el cambio y:

1. **Detección de Cambios** (5-10 segundos)
   - Railway recibe webhook de GitHub
   - Valida que el push es en la rama `master`

2. **Inicialización del Build** (10-20 segundos)
   - Clona el repositorio
   - Checkout de la rama master
   - Lee configuración de `railway.json`

3. **Fase de Build** (2-5 minutos)
   ```bash
   # Railway ejecuta (según railway.json o detección automática):
   cd backend
   chmod +x build.sh
   ./build.sh
   ```
   
   **El script build.sh ejecuta:**
   - Instalación de dependencias: `pip install -r requirements.txt`
   - Recolección de archivos estáticos: `python manage.py collectstatic --no-input`
   - Ejecución de migraciones: `python manage.py migrate --no-input`

4. **Fase de Deploy** (30-60 segundos)
   ```bash
   # Railway inicia el servicio con:
   gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
   ```

5. **Health Check** (si configurado)
   - Railway verifica endpoint: `/api/health/`
   - Espera respuesta HTTP 200

6. **Transición de Tráfico** (5-10 segundos)
   - Despliegue anterior recibe SIGTERM
   - 3 segundos de graceful shutdown (configurable con `RAILWAY_DEPLOYMENT_DRAINING_SECONDS`)
   - Nuevo despliegue recibe todo el tráfico

**Estados del Despliegue:**
- 🟡 `Initializing` - En cola de build
- 🔵 `Building` - Construyendo imagen
- 🟢 `Deploying` - Desplegando contenedor
- ✅ `Active` - Despliegue exitoso y activo
- ❌ `Failed` - Error en build o deploy
- ⚫ `Crashed` - Aplicación crasheó después de estar activa

### 3.2 Monitoreo del Despliegue en Railway

**Dashboard de Railway:**

```
URL: https://railway.app/project/[tu-proyecto-id]
```

**Pasos de monitoreo:**

1. **Abrir Railway Dashboard**
   - Ir a https://railway.app/dashboard
   - Seleccionar proyecto "Gesprecon"
   - Click en servicio "Backend"

2. **Ver Build Logs en Tiempo Real**
   - Tab: "Deployments"
   - Click en el deployment más reciente
   - Sección: "Build Logs"
   
   **Logs esperados:**
   ```
   ✓ Building with Nixpacks
   ✓ Installing Python 3.11
   ✓ Installing dependencies from requirements.txt
   ✓ Running build.sh
   ✓ Collecting static files
   ✓ Running migrations
   ✓ Build completed successfully
   ```

3. **Ver Deploy Logs**
   - Tab: "Deploy Logs"
   
   **Logs esperados:**
   ```
   Starting gunicorn
   [INFO] Listening at: http://0.0.0.0:$PORT
   [INFO] Using worker: sync
   [INFO] Booting worker with pid: XXX
   Application startup complete
   ```

4. **Verificar Estado del Servicio**
   - Status debe cambiar de "Deploying" a "Active"
   - Verificar que el health check pasa (si configurado)

**Comandos CLI de Railway (Alternativa):**

```bash
# Instalar Railway CLI (si no está instalado)
# npm install -g @railway/cli

# Login
railway login

# Ver estado del deployment
railway status

# Ver logs en tiempo real
railway logs
```

### 3.3 Flujo de Despliegue en Vercel (Frontend)

**Activación Automática:**

Simultáneamente al despliegue de Railway, Vercel también se activa:

1. **Detección de Cambios** (5-10 segundos)
   - Vercel recibe webhook de GitHub
   - Valida que el push es en la rama configurada (`master`)

2. **Inicialización del Build** (10-15 segundos)
   - Clona el repositorio
   - Detecta que es proyecto de Vite
   - Lee configuración de `vite.config.ts`

3. **Fase de Build** (1-3 minutos)
   ```bash
   # Vercel ejecuta automáticamente:
   cd frontend
   npm install  # o pnpm install / yarn install
   npm run build
   ```
   
   **El build de Vite ejecuta:**
   - Transpilación de TypeScript
   - Bundling de assets
   - Minificación y optimización
   - Generación de archivos estáticos en `/dist`

4. **Fase de Deploy** (20-40 segundos)
   - Subida de assets al CDN de Vercel
   - Configuración de Edge Network
   - Asignación de URL de producción

5. **Activación** (instantáneo)
   - DNS apunta a nuevo deployment
   - Deployment anterior queda disponible para rollback

**Entornos de Vercel:**
- 🟢 **Production** - Deployment desde `master`
- 🔵 **Preview** - Deployments de otras ramas o PRs
- 💻 **Development** - Local (`npm run dev`)

### 3.4 Monitoreo del Despliegue en Vercel

**Dashboard de Vercel:**

```
URL: https://vercel.com/dashboard
```

**Pasos de monitoreo:**

1. **Abrir Vercel Dashboard**
   - Ir a https://vercel.com/dashboard
   - Seleccionar proyecto "gesprecon-frontend" (o tu nombre de proyecto)

2. **Ver Build Logs**
   - Tab: "Deployments"
   - Click en el deployment más reciente
   - Expandir "Building" stage
   
   **Logs esperados:**
   ```
   ✓ Installing dependencies
   ✓ Running "npm run build"
   ✓ vite v5.x.x building for production...
   ✓ transforming...
   ✓ rendering chunks...
   ✓ build completed in X.XXs
   ```

3. **Ver Estado del Deployment**
   - Status debe cambiar a "Ready"
   - URL del deployment se activa
   - Botón "Visit" se habilita

4. **Verificar Dominio de Producción**
   - Tab: "Domains"
   - Verificar que el dominio principal apunta al nuevo deployment

**CLI de Vercel (Alternativa):**

```bash
# Instalar Vercel CLI (si no está instalado)
# npm install -g vercel

# Login
vercel login

# Ver deployments
vercel ls

# Ver logs del último deployment
vercel logs [deployment-url]
```

### 3.5 Checklist de Monitoreo Durante Despliegue

**Durante los primeros 15 minutos:**

- [ ] **Railway - Backend**
  - [ ] Build inició correctamente
  - [ ] Instalación de dependencias exitosa
  - [ ] Migraciones ejecutadas sin errores
  - [ ] Servicio arrancó (gunicorn running)
  - [ ] Status cambió a "Active"
  
- [ ] **Vercel - Frontend**
  - [ ] Build de Vite completado exitosamente
  - [ ] Assets subidos al CDN
  - [ ] Status cambió a "Ready"
  - [ ] URL de producción accesible

- [ ] **Conectividad**
  - [ ] Frontend puede comunicarse con Backend
  - [ ] Variables de entorno correctas
  - [ ] CORS configurado apropiadamente

---

## ✅ FASE 4: VERIFICACIÓN POST-DESPLIEGUE

### 4.1 Verificación Técnica del Backend (Railway)

**Health Check del Servicio:**

```bash
# Verificar que el servicio responde
# URL de tu backend en Railway
$BACKEND_URL = "https://tu-backend.railway.app"

# Health check endpoint
Invoke-WebRequest -Uri "$BACKEND_URL/api/health/" -Method GET

# Resultado esperado: StatusCode 200
```

**Verificar Endpoints Críticos:**

```bash
# 1. Autenticación
Invoke-WebRequest -Uri "$BACKEND_URL/api/auth/login/" -Method POST `
  -ContentType "application/json" `
  -Body '{"username":"test","password":"test"}'

# 2. CDPs (sin autenticación para test)
Invoke-WebRequest -Uri "$BACKEND_URL/api/presupuestal/cdp/" -Method OPTIONS

# 3. API Root
Invoke-WebRequest -Uri "$BACKEND_URL/api/" -Method GET
```

**Verificar Logs del Backend:**

```bash
# Desde Railway Dashboard
# Deployments → [Latest] → Deploy Logs

# Buscar errores críticos:
# - Database connection errors
# - Missing environment variables
# - Import errors
# - Migration failures
```

**Verificar Base de Datos:**

```bash
# Conectarse a la DB de Railway (desde Railway CLI)
railway run python manage.py shell

# Dentro del shell de Django:
from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal
from apps.nomina.models import Nomina
from django.contrib.auth import get_user_model

# Verificar conteos
User = get_user_model()
print(f"Usuarios: {User.objects.count()}")
print(f"CDPs: {CertificadoDisponibilidadPresupuestal.objects.count()}")
print(f"Nóminas: {Nomina.objects.count()}")

# Verificar último CDP
ultimo_cdp = CertificadoDisponibilidadPresupuestal.objects.last()
print(f"Último CDP: {ultimo_cdp.numero_cdp} - Estado: {ultimo_cdp.estado}")

exit()
```

### 4.2 Verificación Técnica del Frontend (Vercel)

**Acceso a la Aplicación:**

```bash
# URL de tu frontend en Vercel
$FRONTEND_URL = "https://tu-frontend.vercel.app"

# Verificar que carga
Invoke-WebRequest -Uri $FRONTEND_URL -Method GET

# Resultado esperado: StatusCode 200
```

**Verificar Console del Browser:**

1. Abrir el frontend en el navegador
2. Abrir DevTools (F12)
3. Ir a la pestaña "Console"
4. Verificar que no hay errores críticos:
   - ❌ `Failed to load resource`
   - ❌ `CORS error`
   - ❌ `Cannot read property of undefined`
   - ✅ Solo warnings normales son aceptables

**Verificar Network Tab:**

1. DevTools → Network
2. Filtrar por "XHR" o "Fetch"
3. Realizar una acción (ej: login)
4. Verificar requests:
   - ✅ Requests a backend completan con 200/201
   - ✅ No hay 500 (Internal Server Error)
   - ✅ No hay 404 en recursos críticos

### 4.3 Checklist de Funcionalidades Críticas

**⚠️ EJECUTAR EN ORDEN DE PRIORIDAD:**

#### PRIORIDAD ALTA - Funcionalidades Críticas

- [ ] **Autenticación**
  ```
  1. Ir a /login
  2. Ingresar credenciales válidas
  3. Verificar redirección exitosa
  4. Verificar token almacenado
  5. Verificar menú lateral cargado
  ```

- [ ] **Dashboard Principal**
  ```
  1. Verificar que carga sin errores
  2. Verificar widgets/estadísticas
  3. Verificar datos recientes
  ```

- [ ] **Módulo Presupuestal - CDPs**
  ```
  1. Ir a módulo de CDPs
  2. Verificar listado de CDPs carga
  3. Verificar paginación funciona
  4. Crear un nuevo CDP de prueba
  5. Certificar el CDP
  6. Verificar que fecha_expedicion se preserva
  7. Verificar cálculo de saldos es correcto
  ```

- [ ] **Módulo Presupuestal - RPs**
  ```
  1. Ir a módulo de RPs
  2. Verificar listado carga
  3. Crear un RP de prueba
  4. Verificar cálculo de saldos
  ```

- [ ] **Módulo de Nómina (NUEVO)**
  ```
  1. Ir a módulo de Nómina
  2. Verificar interfaz carga
  3. Crear una nómina de prueba
  4. Verificar integración presupuestal
  5. Verificar cálculo de retroactivos
  6. Verificar intereses moratorios
  ```

- [ ] **Módulo de OP - Órdenes de Pago (NUEVO)**
  ```
  1. Ir a módulo de OP
  2. Verificar listado de OPs
  3. Crear una OP de prueba
  4. Verificar integración con RPs
  ```

- [ ] **Módulo de Pagos (NUEVO)**
  ```
  1. Ir a módulo de Pagos
  2. Verificar listado de pagos
  3. Registrar un pago de prueba
  4. Verificar actualización de saldos
  ```

#### PRIORIDAD MEDIA - Funcionalidades Importantes

- [ ] **Gestión de Beneficiarios**
  ```
  1. Verificar listado carga
  2. Crear beneficiario de prueba
  3. Editar beneficiario
  ```

- [ ] **Gestión de Deudores**
  ```
  1. Verificar listado carga
  2. Operaciones CRUD básicas
  ```

- [ ] **Modificaciones Presupuestales**
  ```
  1. Verificar módulo carga
  2. Crear modificación de prueba
  3. Verificar manejo correcto de fechas
  4. Verificar reversión de saldos funciona
  ```

- [ ] **Reportes**
  ```
  1. Verificar generación de reportes
  2. Verificar descarga de PDFs/Excel
  ```

#### PRIORIDAD BAJA - Funcionalidades Secundarias

- [ ] **Perfil de Usuario**
  ```
  1. Verificar edición de perfil
  2. Cambio de contraseña
  ```

- [ ] **Configuraciones**
  ```
  1. Verificar acceso a configuraciones
  2. Verificar guardado de preferencias
  ```

### 4.4 Verificación de Correcciones Específicas

**Corrección de Fechas (Bug Fix Crítico):**

```bash
# Verificar que las fechas ya no se desplazan un día

1. Crear un CDP con fecha 2025-12-19
2. Guardarlo
3. Verificar en la base de datos:
   railway run python manage.py shell
   
   from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal
   cdp = CertificadoDisponibilidadPresupuestal.objects.last()
   print(f"Fecha esperada: 2025-12-19")
   print(f"Fecha guardada: {cdp.fecha_expedicion}")
   
   # Debe ser IGUAL, no un día menos
   
4. Importar CDPs desde Excel
5. Verificar que las fechas se preservan
6. Certificar los CDPs importados
7. Confirmar que fecha_expedicion no cambia
```

**Script de Validación Automática:**

```bash
# Ejecutar script de validación completa
cd backend
python test_validacion_fechas_completa.py

# Resultado esperado: All tests passed ✓
```

### 4.5 Monitoreo de Logs y Errores

**Railway - Backend Logs:**

**Acceso:**
```
Railway Dashboard → [Tu Proyecto] → Backend → Deploy Logs
```

**Qué buscar en los primeros 15-30 minutos:**

```bash
# ✅ BUENAS SEÑALES:
- "Application startup complete"
- "Listening at: http://0.0.0.0:$PORT"
- "Booting worker with pid"
- "POST /api/..." (requests exitosos)

# ❌ SEÑALES DE ALERTA:
- "Exception in"
- "Traceback"
- "ERROR:"
- "Database connection failed"
- "DoesNotExist"
- "500 Internal Server Error"
```

**Vercel - Frontend Logs:**

**Acceso:**
```
Vercel Dashboard → [Tu Proyecto] → Deployments → [Latest] → Function Logs
```

**Qué buscar:**

```bash
# ✅ BUENAS SEÑALES:
- Build completed successfully
- "200 OK" en la mayoría de requests

# ❌ SEÑALES DE ALERTA:
- "Failed to fetch"
- "Network error"
- "Unhandled rejection"
- Muchos 404 o 500
```

**Monitoreo Proactivo con Scripts:**

```powershell
# Script de monitoreo continuo (PowerShell)
$BACKEND_URL = "https://tu-backend.railway.app"
$FRONTEND_URL = "https://tu-frontend.vercel.app"

# Función para verificar endpoints
function Test-Endpoint {
    param($Url, $Name)
    try {
        $response = Invoke-WebRequest -Uri $Url -Method GET -TimeoutSec 10
        Write-Host "✓ $Name - Status: $($response.StatusCode)" -ForegroundColor Green
        return $true
    } catch {
        Write-Host "✗ $Name - Error: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

# Monitorear cada 60 segundos durante 30 minutos
$iterations = 30
for ($i = 1; $i -le $iterations; $i++) {
    Write-Host "`n===== Check #$i of $iterations =====" -ForegroundColor Cyan
    
    $backendOk = Test-Endpoint "$BACKEND_URL/api/health/" "Backend Health"
    $frontendOk = Test-Endpoint $FRONTEND_URL "Frontend"
    
    if ($backendOk -and $frontendOk) {
        Write-Host "✓ All systems operational" -ForegroundColor Green
    } else {
        Write-Host "⚠ Issues detected!" -ForegroundColor Yellow
    }
    
    Start-Sleep -Seconds 60
}
```

### 4.6 Checklist Final de Verificación

**Antes de declarar el despliegue exitoso:**

- [ ] ✅ Backend responde en Railway (health check pasa)
- [ ] ✅ Frontend accesible en Vercel
- [ ] ✅ Base de datos accesible y con datos íntegros
- [ ] ✅ Autenticación funciona correctamente
- [ ] ✅ Todas las funcionalidades críticas verificadas
- [ ] ✅ Módulo de Nómina (nuevo) funciona
- [ ] ✅ Módulos de OP y Pagos (nuevos) funcionan
- [ ] ✅ Corrección de fechas validada
- [ ] ✅ No hay errores críticos en logs
- [ ] ✅ Performance aceptable (tiempos de respuesta < 3s)
- [ ] ✅ CORS configurado correctamente
- [ ] ✅ Assets estáticos cargan correctamente
- [ ] ✅ Navegación entre módulos fluida

---

## 🔄 FASE 5: PLAN DE CONTINGENCIA (ROLLBACK)

### 5.1 Indicadores de Necesidad de Rollback

**⚠️ Ejecutar rollback INMEDIATAMENTE si:**

- ❌ **Backend no arranca** después de 5 minutos del despliegue
- ❌ **Errores 500** generalizados en producción
- ❌ **Base de datos inaccesible** o corrupción de datos
- ❌ **Frontend completamente inaccesible**
- ❌ **Pérdida de funcionalidad crítica** (autenticación, CDPs, etc.)
- ❌ **Errores de migración** que bloquean el servicio
- ❌ **Performance degradada críticamente** (>10s para operaciones básicas)
- ❌ **Datos incorrectos** o corrupción visible en la aplicación

**⚠️ Considerar rollback si:**

- ⚠️ Funcionalidad secundaria no funciona pero críticas sí
- ⚠️ Algunos usuarios reportan problemas pero no todos
- ⚠️ Performance degradada pero tolerable
- ⚠️ Errores intermitentes no críticos

### 5.2 Procedimiento de Rollback en Git

**Opción 1: Revert del Merge Commit (RECOMENDADO)**

Esta opción crea un nuevo commit que deshace los cambios, preservando el historial.

```bash
# 1. Identificar el merge commit a revertir
git log --oneline --graph -5
# Buscar el commit de merge más reciente

# Ejemplo de salida:
# * abc1234 (HEAD -> master, origin/master) Merge branch 'develop' into master
# |\
# | * def5678 (origin/develop, develop) fix: Corrección de fechas
# | * ghi9012 feat: Módulo de nómina
# ...

# 2. Revertir el merge commit
# Usa el SHA del merge commit (abc1234 en el ejemplo)
git revert -m 1 abc1234

# Explicación del flag -m 1:
# -m 1 = mantener los cambios del padre 1 (master)
# -m 2 = mantener los cambios del padre 2 (develop)
# En un merge de develop a master, queremos -m 1

# 3. Editar el mensaje del commit (se abrirá editor)
# Mensaje sugerido:
# "Revert: Rollback deployment from develop due to critical issues
# 
# Issues encountered:
# - [Describir problemas encontrados]
# 
# Reverted commit: abc1234
# Original merge: chore: Release - Integrate develop into master"

# 4. Guardar y cerrar el editor

# 5. Verificar el revert
git log --oneline -3
# Debe mostrar el nuevo commit de revert

# 6. Push del rollback
git push origin master

# ⚠️ ADVERTENCIA: Esto activará un nuevo despliegue automático
```

**Opción 2: Reset Hard (USO SOLO EN EMERGENCIA)**

⚠️ **PELIGRO:** Esta opción reescribe el historial. Solo usar si el merge NO ha sido pusheado al remoto o en emergencias extremas con coordinación del equipo.

```bash
# 1. Identificar el commit justo ANTES del merge problemático
git log --oneline --graph -10

# Ejemplo:
# * abc1234 (HEAD -> master, origin/master) Merge branch 'develop'  ← ESTE es el problema
# * xyz7890 Previous stable commit  ← QUEREMOS VOLVER AQUÍ

# 2. Reset hard al commit anterior
git reset --hard xyz7890

# 3. Forzar push (reescribe historial en remoto)
git push origin master --force

# ⚠️ CRÍTICO: 
# - Informar a TODO el equipo ANTES de hacer force push
# - Todos deben sincronizar después con: git fetch origin; git reset --hard origin/master
```

**Opción 3: Crear Branch de Hotfix (PARA PROBLEMAS PARCIALES)**

Si solo necesitas corregir un problema específico sin revertir todo:

```bash
# 1. Crear branch desde master actual
git checkout -b hotfix/fix-critical-issue

# 2. Hacer la corrección necesaria
code [archivo-a-corregir]

# 3. Commit de la corrección
git add .
git commit -m "hotfix: Fix critical issue in [módulo]"

# 4. Merge del hotfix a master
git checkout master
git merge hotfix/fix-critical-issue --no-ff

# 5. Push
git push origin master

# 6. Hacer merge también a develop
git checkout develop
git merge hotfix/fix-critical-issue --no-ff
git push origin develop

# 7. Eliminar branch de hotfix
git branch -d hotfix/fix-critical-issue
```

### 5.3 Rollback en Railway (Backend)

**Opción A: Desde Railway Dashboard (MÁS RÁPIDO)**

```
1. Ir a Railway Dashboard
   https://railway.app/project/[tu-proyecto-id]

2. Navegar a: Backend Service → Deployments

3. Encontrar el deployment anterior estable
   - Debe estar marcado como "Removed" 
   - Verificar que fue el último deployment activo antes del problemático
   - Verificar la fecha/hora para confirmar

4. Click en los tres puntos (⋮) del deployment anterior

5. Seleccionar "Rollback"
   
6. Confirmar la acción
   
7. Esperar que el deployment anterior se reactive (1-2 minutos)
   - Status cambiará de "Removed" a "Active"
   - El deployment problemático pasará a "Removed"

8. Verificar que el servicio responde correctamente
   Invoke-WebRequest -Uri "https://tu-backend.railway.app/api/health/"
```

**⚠️ LIMITACIÓN IMPORTANTE:**
- Railway solo permite rollback a deployments dentro del período de retención de tu plan
- **Free Plan:** 7 días
- **Hobby Plan:** 30 días
- **Pro Plan:** 90 días

**Opción B: Desde Railway CLI**

```bash
# 1. Ver lista de deployments
railway status

# 2. Ver deployments anteriores
railway logs --deployment [deployment-id-anterior]

# 3. Hacer rollback
railway rollback [deployment-id-anterior]

# 4. Confirmar
railway status
```

**Opción C: Forzar Re-deploy del Commit Anterior (Si rollback no disponible)**

Si el deployment anterior ya no está disponible para rollback:

```bash
# Después de hacer git revert o git reset (según Opción 1 o 2)
# Railway detectará el nuevo push y desplegará automáticamente

# Monitorear el nuevo deployment
# Railway Dashboard → Deployments → Ver logs del nuevo deployment
```

### 5.4 Rollback en Vercel (Frontend)

**Opción A: Desde Vercel Dashboard (INSTANTÁNEO)**

```
1. Ir a Vercel Dashboard
   https://vercel.com/dashboard

2. Seleccionar tu proyecto
   
3. Ir a: Deployments tab

4. Encontrar el deployment anterior estable
   - Buscar por fecha/hora antes del deployment problemático
   - Verificar que tiene status "Ready"
   - Click en el deployment para ver detalles

5. Dentro del deployment, click en el botón "..." (More)

6. Seleccionar "Promote to Production"
   
7. Confirmar la promoción
   
8. El cambio es INSTANTÁNEO
   - DNS se actualiza automáticamente
   - Tráfico se redirige al deployment anterior
   - No requiere re-build

9. Verificar que el frontend funciona
   Abrir en navegador: https://tu-frontend.vercel.app
```

**Ventajas del Rollback en Vercel:**
- ✅ **Instantáneo** (< 5 segundos)
- ✅ **No requiere re-build**
- ✅ **Todos los deployments se guardan indefinidamente**
- ✅ **Rollback de rollback también disponible**

**Opción B: Desde Vercel CLI**

```bash
# 1. Ver lista de deployments
vercel ls

# 2. Seleccionar deployment anterior
# Copiar la URL del deployment

# 3. Promover a producción
vercel alias set [deployment-url] [tu-dominio.vercel.app]

# 4. Verificar
vercel ls  # El deployment seleccionado debe aparecer como "PRODUCTION"
```

**Opción C: Crear Nuevo Deployment desde Commit Anterior**

```bash
# Si prefieres crear un nuevo deployment

# 1. Asegurarte de que Git está en el commit correcto
git log --oneline -3

# 2. Forzar nuevo deployment desde Vercel CLI
vercel --prod

# 3. O usar Deploy Hook desde dashboard de Vercel
# Settings → Git → Deploy Hooks → Copiar URL
# Hacer POST request: Invoke-WebRequest -Uri [deploy-hook-url] -Method POST
```

### 5.5 Restauración de Base de Datos (SI ES NECESARIO)

**⚠️ CRÍTICO:** Solo ejecutar si hay corrupción o pérdida de datos. No necesario para rollbacks simples.

**Prerequisito:** Tener el backup creado en Fase 1, Paso 1.5

**Paso 1: Descargar Backup**

```bash
# Si el backup está en local
$BACKUP_FILE = "backup_pre_deploy_20251219.json"

# Si el backup está en Railway o cloud storage
# Descargarlo primero
```

**Paso 2: Detener Solicitudes a la Aplicación (Opcional pero Recomendado)**

```bash
# Opción 1: Poner página de mantenimiento
# Cambiar variable de entorno en Railway:
# MAINTENANCE_MODE=true

# Opción 2: Pausar deployment
# Railway Dashboard → Service → Settings → Pause Service
```

**Paso 3: Restaurar Datos**

```bash
# Método 1: Usando Django loaddata (Para backups de dumpdata)
railway run python manage.py loaddata $BACKUP_FILE

# Método 2: Usando pg_restore (Para backups de PostgreSQL)
# 1. Obtener DATABASE_URL de Railway
railway variables

# 2. Restaurar con pg_restore
# $DATABASE_URL = "postgresql://..."
# pg_restore --clean --no-owner --no-acl -d $DATABASE_URL $BACKUP_FILE

# Método 3: Desde Railway Dashboard
# Railway → PostgreSQL Service → Backups → Restore
```

**Paso 4: Verificar Restauración**

```bash
# Verificar conteos de registros
railway run python manage.py shell

from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal
from django.contrib.auth import get_user_model

User = get_user_model()
print(f"Usuarios: {User.objects.count()}")
print(f"CDPs: {CertificadoDisponibilidadPresupuestal.objects.count()}")

# Verificar último registro
ultimo = CertificadoDisponibilidadPresupuestal.objects.last()
print(f"Último CDP: {ultimo.numero_cdp}")

exit()
```

**Paso 5: Reanudar Servicio**

```bash
# Si se pausó el servicio
# Railway Dashboard → Service → Resume

# Si se activó modo mantenimiento
# Railway Dashboard → Variables → MAINTENANCE_MODE = false
```

### 5.6 Comunicación Durante Rollback

**Plantilla de Comunicación al Equipo:**

```
ASUNTO: [URGENTE] Rollback de Despliegue a Producción - Gesprecon

Equipo,

Hemos ejecutado un rollback del despliegue a producción debido a:
[Describir problema encontrado]

ACCIONES TOMADAS:
✓ Rollback de código a versión anterior en GitHub
✓ Rollback de backend en Railway
✓ Rollback de frontend en Vercel
[✓ Restauración de base de datos - SI APLICA]

ESTADO ACTUAL:
- Sistema restaurado a versión estable anterior
- Funcionalidades críticas operativas
- Tiempo de inactividad: [XX minutos]

PRÓXIMOS PASOS:
1. Análisis de root cause del fallo
2. Corrección de issues en rama develop
3. Re-test exhaustivo
4. Nuevo intento de despliegue: [Fecha/Hora]

ACCIÓN REQUERIDA (DESARROLLADORES):
- Sincronizar rama local con remoto:
  git fetch origin
  git checkout master
  git reset --hard origin/master

Gracias,
[Tu Nombre]
```

### 5.7 Checklist de Rollback Completo

**Verificar que el rollback fue exitoso:**

- [ ] ✅ Git revertido a commit estable en `origin/master`
- [ ] ✅ Railway backend desplegó versión anterior
- [ ] ✅ Railway backend responde correctamente (health check)
- [ ] ✅ Vercel frontend desplegó versión anterior
- [ ] ✅ Vercel frontend accesible y funcional
- [ ] ✅ Base de datos íntegra (si hubo restauración)
- [ ] ✅ Autenticación funciona
- [ ] ✅ Funcionalidades críticas operativas
- [ ] ✅ No hay errores críticos en logs
- [ ] ✅ Equipo notificado del rollback
- [ ] ✅ Postmortem iniciado para analizar el fallo
- [ ] ✅ Develop branch actualizado (si es necesario)

### 5.8 Post-Rollback: Análisis y Corrección

**Después del rollback exitoso:**

```bash
# 1. Crear branch para análisis
git checkout develop
git checkout -b analysis/deployment-failure-[fecha]

# 2. Documentar el problema
# Crear archivo: POSTMORTEM_[fecha].md

# 3. Reproducir el problema en ambiente local/dev
# Identificar root cause

# 4. Aplicar fix
git checkout develop
git checkout -b hotfix/fix-deployment-issue

# ... hacer correcciones ...

git commit -m "fix: [Descripción del fix]"
git push origin hotfix/fix-deployment-issue

# 5. Crear PR para revisión
# Asegurar testing exhaustivo

# 6. Merge a develop
git checkout develop
git merge hotfix/fix-deployment-issue
git push origin develop

# 7. Ejecutar tests nuevamente
cd backend
python manage.py test

# 8. Cuando esté listo, reintentar despliegue
# Volver a FASE 1 de este documento
```

---

## 📚 APÉNDICES

### Apéndice A: Comandos de Referencia Rápida

**Git:**
```bash
# Ver branches
git branch -a

# Ver commits entre branches
git log master..develop --oneline

# Ver diferencias
git diff master..develop --stat

# Merge con --no-ff
git merge develop --no-ff

# Revert merge
git revert -m 1 [commit-sha]

# Reset hard (PELIGRO)
git reset --hard [commit-sha]
```

**Railway CLI:**
```bash
# Login
railway login

# Ver status
railway status

# Ver logs
railway logs

# Ejecutar comando
railway run [comando]

# Ver variables
railway variables
```

**Vercel CLI:**
```bash
# Login
vercel login

# Listar deployments
vercel ls

# Ver logs
vercel logs [deployment-url]

# Deploy a producción
vercel --prod
```

**Django (Railway):**
```bash
# Shell
railway run python manage.py shell

# Migraciones
railway run python manage.py migrate

# Crear superuser
railway run python manage.py createsuperuser

# Collectstatic
railway run python manage.py collectstatic
```

### Apéndice B: URLs Importantes

**Proyecto:**
- GitHub Repo: https://github.com/Ing-Eduardo-E/Gesprecon
- Branch Master: https://github.com/Ing-Eduardo-E/Gesprecon/tree/master
- Branch Develop: https://github.com/Ing-Eduardo-E/Gesprecon/tree/develop

**Plataformas:**
- Railway Dashboard: https://railway.app/dashboard
- Vercel Dashboard: https://vercel.com/dashboard
- GitHub Actions: https://github.com/Ing-Eduardo-E/Gesprecon/actions

**Documentación:**
- Railway Docs: https://docs.railway.com/
- Vercel Docs: https://vercel.com/docs
- Git Docs: https://git-scm.com/docs

### Apéndice C: Variables de Entorno Requeridas

**Backend (Railway):**
```env
# Django Core
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=[Generado en Railway]

# Database
DATABASE_URL=[Auto-provisto por Railway PostgreSQL]

# Security
ALLOWED_HOSTS=.railway.app,.up.railway.app
CORS_ALLOWED_ORIGINS=https://tu-frontend.vercel.app

# Python
PYTHON_VERSION=3.11
```

**Frontend (Vercel):**
```env
# API
VITE_API_URL=https://tu-backend.railway.app

# Environment
VITE_ENVIRONMENT=production
```

### Apéndice D: Contactos de Emergencia

**Equipo Técnico:**
- Desarrollador Principal: [Nombre] - [Email/Teléfono]
- DevOps/Infraestructura: [Nombre] - [Email/Teléfono]
- Product Owner: [Nombre] - [Email/Teléfono]

**Soporte de Plataformas:**
- Railway Support: https://railway.app/help
- Vercel Support: https://vercel.com/support
- GitHub Support: https://support.github.com/

### Apéndice E: Checklist de Pre-Despliegue (Imprimir)

```
□ Backup de base de datos creado y guardado
□ Todos los tests pasan
□ Build de producción exitoso
□ Pull Request revisado y aprobado
□ Variables de entorno verificadas
□ Equipo notificado del despliegue
□ Ventana de mantenimiento comunicada (si aplica)
□ Plan de rollback entendido
□ Contactos de emergencia disponibles
□ Documentación actualizada
```

### Apéndice F: Troubleshooting Común

**Problema: Build falla en Railway**
```bash
# Verificar logs de build
railway logs

# Problemas comunes:
# - requirements.txt desactualizado
# - Migrations con errores
# - Variables de entorno faltantes

# Solución:
# 1. Verificar requirements.txt
# 2. Verificar que todas las migraciones son válidas
# 3. Verificar variables de entorno en Railway Dashboard
```

**Problema: Frontend no se conecta a Backend**
```bash
# Verificar CORS
# En Railway → Variables → CORS_ALLOWED_ORIGINS debe incluir dominio de Vercel

# Verificar API URL
# En Vercel → Settings → Environment Variables → VITE_API_URL

# Verificar en browser console
# Debe mostrar requests a la URL correcta del backend
```

**Problema: Migraciones fallan**
```bash
# Conectarse a Railway
railway run python manage.py showmigrations

# Ver migraciones pendientes
railway run python manage.py migrate --plan

# Si hay conflicto, resolver localmente primero
python manage.py makemigrations --merge
```

### Apéndice G: Métricas de Éxito del Despliegue

**KPIs a monitorear en las primeras 24 horas:**

- **Availability:** > 99.9% uptime
- **Response Time:** < 2s para operaciones CRUD
- **Error Rate:** < 0.1% de requests con 500
- **Successful Logins:** > 95% de intentos exitosos
- **Database Queries:** < 100ms promedio
- **Build Time:** < 5 minutos (backend), < 3 minutos (frontend)

**Herramientas de monitoreo:**
- Railway Metrics Dashboard
- Vercel Analytics
- Browser DevTools Performance Tab

---

## ✅ CONCLUSIÓN

Este plan de despliegue ha sido diseñado para garantizar una transición segura y controlada desde `develop` hacia `master` (producción).

**Puntos Clave:**
1. ✅ Seguir el plan **paso a paso** sin saltarse fases
2. ✅ **Verificar** exhaustivamente cada etapa antes de continuar
3. ✅ Mantener **comunicación constante** con el equipo
4. ✅ Tener el **plan de rollback** siempre disponible
5. ✅ **Documentar** cualquier desviación o problema

**En caso de duda:**
- Pausar el proceso
- Consultar con el equipo
- Verificar logs y documentación
- No forzar si algo no está claro

**Recuerda:**
> "Un despliegue exitoso no es el más rápido, sino el más seguro y controlado."

---

**Documento preparado por:** [Tu Nombre]  
**Fecha:** 19 de diciembre de 2025  
**Versión:** 1.0  
**Próxima revisión:** Post-despliegue

---

**FIRMAS DE APROBACIÓN:**

- [ ] Desarrollador Principal: _______________ Fecha: ______
- [ ] DevOps/Infraestructura: _______________ Fecha: ______
- [ ] Product Owner: _______________ Fecha: ______

---

**REGISTRO DE DESPLIEGUE:**

| Fecha | Ejecutado por | Resultado | Notas |
|-------|---------------|-----------|--------|
|       |               |           |        |
|       |               |           |        |

---

**FIN DEL DOCUMENTO**
