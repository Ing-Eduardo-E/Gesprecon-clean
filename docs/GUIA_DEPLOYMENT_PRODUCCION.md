# Guía de Deployment Continuo - Gesprecon

**Actualizado:** 12 de diciembre de 2025

Esta guía te ayudará a establecer un flujo de trabajo para desplegar a producción mientras sigues desarrollando en local.

---

## 📋 Tabla de Contenidos

1. [Estrategia de Branching](#estrategia-de-branching)
2. [Configuración de Entornos](#configuración-de-entornos)
3. [Proceso de Deployment](#proceso-de-deployment)
4. [CI/CD con GitHub Actions](#cicd-con-github-actions)
5. [Opciones de Hosting](#opciones-de-hosting)
6. [Checklist de Producción](#checklist-de-producción)

---

## 🌳 Estrategia de Branching

Recomiendo usar **GitHub Flow simplificado** para tu caso:

```
main (producción)
  ↑
  │ merge cuando funciona
  │
develop (pruebas)
  ↑
  │ merge features
  │
feature/xxx (desarrollo)
```

### Ramas Principales

- **`main`**: Código en producción - Solo merge desde `develop` cuando está probado
- **`develop`**: Rama de integración - Aquí pruebas antes de producción  
- **`feature/xxx`**: Ramas de desarrollo - Una por funcionalidad

### Flujo de Trabajo Diario

```bash
# 1. Crear una nueva feature
git checkout develop
git pull origin develop
git checkout -b feature/nueva-funcionalidad

# 2. Desarrollar y hacer commits frecuentes
git add .
git commit -m "feat: descripción del cambio"
git push origin feature/nueva-funcionalidad

# 3. Cuando funciona, mergear a develop
git checkout develop
git merge feature/nueva-funcionalidad
git push origin develop

# 4. Probar en develop, si todo OK, mergear a main
git checkout main
git pull origin main
git merge develop
git push origin main  # ← Esto despliega automáticamente a producción
```

---

## ⚙️ Configuración de Entornos

### Estructura de Variables de Entorno

#### **Local (.env)**
```env
DEBUG=True
SECRET_KEY=tu-secret-key-desarrollo
DATABASE_URL=postgresql://postgres:password@localhost:5432/gesprecon_dev
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173
```

#### **Develop/Staging (.env.staging)**
```env
DEBUG=False
SECRET_KEY=secret-key-staging-diferente
DATABASE_URL=postgresql://user:pass@host:5432/gesprecon_staging
ALLOWED_HOSTS=gesprecon-staging.railway.app
CORS_ALLOWED_ORIGINS=https://gesprecon-staging.netlify.app
```

#### **Production (.env.production)**
```env
DEBUG=False
SECRET_KEY=secret-key-produccion-super-segura
DATABASE_URL=postgresql://user:pass@host:5432/gesprecon_prod
ALLOWED_HOSTS=gesprecon.railway.app,tudominio.com
CORS_ALLOWED_ORIGINS=https://app.tudominio.com
```

### Configurar Django para Múltiples Entornos

Actualiza `backend/config/settings.py`:

```python
import os
from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent

# Detectar entorno
ENVIRONMENT = config('ENVIRONMENT', default='development')

# Security
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)

# Hosts
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='').split(',')

# Database
import dj_database_url
DATABASES = {
    'default': dj_database_url.config(
        default=config('DATABASE_URL'),
        conn_max_age=600,
        conn_health_checks=True,
    )
}

# CORS
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='').split(',')

# Static files (solo en producción)
if not DEBUG:
    STATIC_ROOT = BASE_DIR / 'staticfiles'
    STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

---

## 🚀 Proceso de Deployment

### Opción 1: Railway (Recomendado para Django + PostgreSQL)

**¿Por qué Railway?**
- PostgreSQL incluido gratuitamente (500MB)
- Deploy automático desde GitHub
- $5/mes por proyecto (incluye backend + DB)
- Fácil configuración

**Pasos:**

1. **Crear cuenta en Railway**
   - Ir a [railway.app](https://railway.app)
   - Conectar con GitHub

2. **Crear Proyecto desde Repo**
   ```
   New Project → Deploy from GitHub repo → Seleccionar Gesprecon
   ```

3. **Añadir PostgreSQL**
   ```
   Add Service → Database → PostgreSQL
   ```

4. **Configurar Variables de Entorno** (en Railway Dashboard)
   ```
   ENVIRONMENT=production
   DEBUG=False
   SECRET_KEY=[Generate]
   DATABASE_URL=[Auto-rellenado por Railway]
   ALLOWED_HOSTS=*.railway.app
   CORS_ALLOWED_ORIGINS=tu-frontend-url
   PYTHON_VERSION=3.11
   ```

5. **Configurar Build Command**
   ```bash
   cd backend && pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate
   ```

6. **Configurar Start Command**
   ```bash
   cd backend && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
   ```

7. **Configurar Deployment Trigger**
   - Branch: `main` para producción
   - Branch: `develop` para staging (crear otro servicio)

### Opción 2: Render (Alternativa)

**Ventajas:**
- Free tier más generoso (750hrs/mes)
- PostgreSQL gratis con limitaciones

**Crear `render.yaml` en la raíz:**

```yaml
databases:
  - name: gesprecon-db
    plan: free
    databaseName: gesprecon
    user: gesprecon

services:
  - type: web
    name: gesprecon-backend
    runtime: python
    plan: free
    buildCommand: 'cd backend && pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate'
    startCommand: 'cd backend && gunicorn config.wsgi:application'
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: gesprecon-db
          property: connectionString
      - key: SECRET_KEY
        generateValue: true
      - key: DEBUG
        value: False
      - key: PYTHON_VERSION
        value: 3.11.0
```

### Frontend (Vite + React)

**Opciones:**

1. **Vercel** (Recomendado)
   - Gratis ilimitado
   - Deploy automático desde GitHub
   - CDN global

2. **Netlify**
   - Similar a Vercel
   - Build: `cd frontend && npm run build`
   - Publish: `frontend/dist`

**Configurar Variables en Vercel/Netlify:**
```env
VITE_API_URL=https://tu-backend.railway.app
VITE_ENVIRONMENT=production
```

---

## 🤖 CI/CD con GitHub Actions

Crea `.github/workflows/deploy.yml`:

```yaml
name: Deploy to Production

on:
  push:
    branches:
      - main

jobs:
  test-backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432

    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      
      - name: Run tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test_db
          SECRET_KEY: test-secret-key
          DEBUG: False
        run: |
          cd backend
          python manage.py test

  test-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      
      - name: Install dependencies
        run: |
          cd frontend
          pnpm install --frozen-lockfile
      
      - name: Run tests
        run: |
          cd frontend
          pnpm run test:ci

      - name: Build
        run: |
          cd frontend
          pnpm run build

  deploy-backend:
    needs: [test-backend, test-frontend]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Deploy to Railway
        run: |
          # Railway detecta automáticamente los cambios en main
          echo "Backend deploying automatically via Railway"

  deploy-frontend:
    needs: [test-backend, test-frontend]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Deploy to Vercel
        run: |
          # Vercel detecta automáticamente los cambios en main
          echo "Frontend deploying automatically via Vercel"
```

Para `develop`, crea `.github/workflows/deploy-staging.yml` (igual pero apuntando a branch develop).

---

## 📊 Opciones de Hosting - Comparativa

| Servicio | Backend | Base de Datos | Frontend | Precio | Mejor Para |
|----------|---------|---------------|----------|--------|------------|
| **Railway** | ✅ Django/Gunicorn | ✅ PostgreSQL 500MB | ❌ | $5/mes | Backend + DB juntos |
| **Render** | ✅ Django/Gunicorn | ✅ PostgreSQL 256MB | ✅ Static | Gratis (limitado) | Proyectos pequeños |
| **Vercel** | ❌ | ❌ | ✅ Vite/React | Gratis | Frontend únicamente |
| **Netlify** | ❌ | ❌ | ✅ Vite/React | Gratis | Frontend únicamente |
| **Fly.io** | ✅ Django | ✅ PostgreSQL 1GB | ❌ | $0-5/mes | Backend escalable |

**Mi recomendación para Gesprecon:**
- **Backend + DB**: Railway ($5/mes)
- **Frontend**: Vercel (Gratis)
- **Total**: $5/mes con deploy automático

---

## ✅ Checklist de Producción

### Backend Django

- [ ] `DEBUG = False` en producción
- [ ] `SECRET_KEY` diferente y segura en cada entorno
- [ ] `ALLOWED_HOSTS` configurado correctamente
- [ ] `CORS_ALLOWED_ORIGINS` solo dominios necesarios
- [ ] Base de datos PostgreSQL (no SQLite)
- [ ] Migraciones aplicadas automáticamente
- [ ] `collectstatic` ejecutado en build
- [ ] Gunicorn como servidor WSGI
- [ ] WhiteNoise para archivos estáticos
- [ ] Variables de entorno en servicio (no en código)
- [ ] Logs configurados
- [ ] Backup de base de datos configurado

### Frontend Vite

- [ ] `VITE_API_URL` apunta a producción
- [ ] Build optimizado (`npm run build`)
- [ ] Variables de entorno en Vercel/Netlify
- [ ] Rutas configuradas correctamente (SPA)
- [ ] HTTPS habilitado
- [ ] Dominio personalizado (opcional)

### Git

- [ ] `.env` en `.gitignore`
- [ ] Branches `main` y `develop` creadas
- [ ] Protected branches configuradas en GitHub
- [ ] Commits descriptivos
- [ ] Tags para versiones importantes

---

## 🔄 Flujo Completo de Ejemplo

```bash
# Día 1: Desarrollar nueva feature
git checkout develop
git checkout -b feature/agregar-reportes
# ... hacer cambios ...
git add .
git commit -m "feat: agregar módulo de reportes"
git push origin feature/agregar-reportes

# Crear Pull Request en GitHub: feature/agregar-reportes → develop
# Revisar código, mergear

# Día 2: Probar en staging
git checkout develop
git pull origin develop
# Railway detecta cambio en develop y despliega a staging automáticamente
# Probar en https://gesprecon-staging.railway.app

# Día 3: Todo funciona, llevar a producción
git checkout main
git merge develop
git push origin main
# Railway detecta cambio en main y despliega a producción automáticamente
# Usuarios ven cambios en https://gesprecon.railway.app
```

---

## 🛠️ Comandos Útiles

```bash
# Ver estado de deployment en Railway
railway status

# Ver logs en Railway
railway logs

# Ejecutar comando en producción
railway run python manage.py createsuperuser

# Rollback a versión anterior (en Railway Dashboard)
# Deployments → Seleccionar versión anterior → Redeploy

# Crear backup de BD
railway run pg_dump $DATABASE_URL > backup.sql

# Restaurar backup
railway run psql $DATABASE_URL < backup.sql
```

---

## 🚨 Problemas Comunes

### Error: ModuleNotFoundError en producción
**Solución**: Verificar que `requirements.txt` esté actualizado
```bash
pip freeze > requirements.txt
git add requirements.txt
git commit -m "chore: actualizar dependencias"
```

### Error: Static files no se cargan
**Solución**: Verificar WhiteNoise y collectstatic
```python
# settings.py
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Debe estar aquí
    # ...
]
```

### Error: CORS al llamar API desde frontend
**Solución**: Actualizar `CORS_ALLOWED_ORIGINS` en variables de entorno

### Error: Database connection refused
**Solución**: Verificar que `DATABASE_URL` esté configurada correctamente

---

## 📚 Recursos Adicionales

- [GitHub Flow Oficial](https://docs.github.com/en/get-started/using-github/github-flow)
- [Railway Docs](https://docs.railway.app/)
- [Render Django Guide](https://render.com/docs/deploy-django)
- [Vercel Deployment](https://vercel.com/docs/deployments/overview)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/)

---

## 💡 Próximos Pasos

1. **Configurar entorno de staging en Railway**
   - Crear nuevo servicio desde branch `develop`
   - Conectar a base de datos de prueba

2. **Configurar GitHub Actions**
   - Crear workflows para tests automáticos
   - Configurar notificaciones en caso de fallo

3. **Implementar monitoreo**
   - Railway tiene métricas incorporadas
   - Considerar Sentry para error tracking

4. **Documentar endpoints API**
   - Ya tienes Swagger configurado
   - Compartir URL de docs con equipo

5. **Configurar dominio personalizado**
   - Comprar dominio (ej: gesprecon.com)
   - Configurar en Railway y Vercel

---

**¿Preguntas?** Revisa esta guía o contacta al equipo de desarrollo.
