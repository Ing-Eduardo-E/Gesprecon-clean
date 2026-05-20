# 🚀 Setup de Deployment para Gesprecon

**Fecha:** 12 de diciembre de 2025

Este documento te guía paso a paso para configurar el deployment automático de Gesprecon.

---

## ✅ Lo que ya está hecho

He configurado todo el sistema de deployment continuo para ti:

1. **Estructura de Branches**
   - ✅ Branch `main` creado (para producción)
   - ✅ Branch `develop` creado (para staging)
   - ✅ Configuración de Git Flow simplificado

2. **Archivos de Configuración**
   - ✅ `backend/build.sh` - Script de build para Railway/Render
   - ✅ `render.yaml` - Configuración completa para Render
   - ✅ `backend/.env.example` - Template de variables de entorno
   - ✅ `.github/workflows/` - CI/CD con GitHub Actions

3. **Documentación Completa**
   - ✅ `docs/GUIA_DEPLOYMENT_PRODUCCION.md` - Guía detallada
   - ✅ `docs/WORKFLOW_VISUAL.md` - Diagramas y visualizaciones
   - ✅ `DEPLOYMENT.md` - Guía rápida de referencia

---

## 🎯 Próximos Pasos (Lo que tú debes hacer)

### Paso 1: Push a GitHub

```bash
# Estás en branch master con 17 commits adelantados
git push origin master

# Subir también el branch develop
git checkout develop
git push -u origin develop

# Volver a master
git checkout master
```

### Paso 2: Configurar Railway (Backend + PostgreSQL)

**Tiempo estimado: 5-10 minutos**

1. **Ir a Railway**
   - Navegar a https://railway.app
   - Sign in con tu cuenta de GitHub
   - O crear cuenta nueva

2. **Crear Proyecto**
   ```
   Dashboard → New Project → Deploy from GitHub repo
   ```
   - Autorizar Railway a acceder a tu GitHub (si es primera vez)
   - Seleccionar repositorio: `Ing-Eduardo-E/Gesprecon`
   - Click en "Deploy Now"

3. **Añadir PostgreSQL**
   ```
   En tu proyecto → New → Database → Add PostgreSQL
   ```
   - Railway creará automáticamente la base de datos
   - La variable `DATABASE_URL` se agregará automáticamente

4. **Configurar Variables de Entorno**
   
   En tu servicio de backend:
   ```
   Settings → Variables
   ```
   
   Agregar estas variables:
   
   | Variable | Valor |
   |----------|-------|
   | `ENVIRONMENT` | `production` |
   | `DEBUG` | `False` |
   | `SECRET_KEY` | Click "Generate" para crear uno aleatorio |
   | `ALLOWED_HOSTS` | `.railway.app,.up.railway.app` |
   | `CORS_ALLOWED_ORIGINS` | `https://tu-frontend.vercel.app` (lo actualizarás después) |
   | `PYTHON_VERSION` | `3.11` |

   > 💡 `DATABASE_URL` ya está configurada automáticamente por Railway

5. **Configurar Build y Start Commands**
   
   ```
   Settings → Build & Deploy
   ```
   
   - **Root Directory**: `backend`
   - **Build Command**: `chmod +x build.sh && ./build.sh`
   - **Start Command**: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`

6. **Configurar Branch de Deployment**
   
   ```
   Settings → Service → Source
   ```
   
   - Branch: `main` ✓
   - Watchpaths: Dejar vacío (o especificar `backend/**` si quieres)

7. **Deploy Inicial**
   
   Railway debería empezar a deployar automáticamente. Si no:
   ```
   Deployments → Deploy Latest Commit
   ```

8. **Obtener URL**
   
   Una vez deployado:
   ```
   Settings → Networking → Generate Domain
   ```
   
   Obtendrás algo como: `https://gesprecon-production.up.railway.app`

### Paso 3: Configurar Vercel (Frontend)

**Tiempo estimado: 5 minutos**

1. **Ir a Vercel**
   - Navegar a https://vercel.com
   - Sign in con tu cuenta de GitHub

2. **Importar Proyecto**
   ```
   Dashboard → Add New → Project → Import Git Repository
   ```
   - Seleccionar: `Ing-Eduardo-E/Gesprecon`
   - Click en "Import"

3. **Configurar Build**
   
   Vercel detectará automáticamente que es un proyecto Vite, pero verifica:
   
   - **Framework Preset**: Vite
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
   - **Install Command**: `npm ci`

4. **Variables de Entorno**
   
   ```
   Project Settings → Environment Variables
   ```
   
   Agregar:
   
   | Variable | Valor | Environment |
   |----------|-------|-------------|
   | `VITE_API_URL` | URL de Railway del paso 2 | Production |
   | `VITE_ENVIRONMENT` | `production` | Production |

   Ejemplo:
   ```
   VITE_API_URL=https://gesprecon-production.up.railway.app
   ```

5. **Configurar Branch**
   
   ```
   Settings → Git → Production Branch
   ```
   
   - Production Branch: `main` ✓

6. **Deploy**
   
   ```
   Deployments → Redeploy
   ```
   
   O simplemente hacer push a `main` y Vercel deployará automáticamente.

7. **Obtener URL**
   
   Vercel te dará una URL como: `https://gesprecon.vercel.app`

8. **Actualizar CORS en Railway**
   
   Volver a Railway y actualizar:
   ```
   CORS_ALLOWED_ORIGINS=https://gesprecon.vercel.app
   ```
   
   Railway redeployará automáticamente.

### Paso 4: Configurar Entorno de Staging (Opcional pero Recomendado)

**Para tener un ambiente de pruebas antes de producción**

1. **Railway - Crear Servicio de Staging**
   ```
   New Service → Deploy from GitHub repo → Gesprecon
   ```
   - Mismas configuraciones pero:
     - Branch: `develop`
     - Nombre: `gesprecon-staging`
     - Base de datos: Crear nueva o usar la misma

2. **Vercel - Configurar Preview Deployments**
   ```
   Settings → Git → Enable Automatic Preview Deployments
   ```
   - Branch Pattern: `develop`
   - Vercel creará URLs de preview automáticamente

### Paso 5: Configurar GitHub Branch Protection (Recomendado)

**Para evitar pushes accidentales a main**

```
GitHub → Tu Repo → Settings → Branches → Add Rule
```

Para `main`:
- ✅ Require a pull request before merging
- ✅ Require status checks to pass before merging
- ✅ Require branches to be up to date before merging

Para `develop`:
- ✅ Require a pull request before merging (opcional)

---

## 🧪 Probar el Setup

### Test 1: Deploy Inicial

```bash
# Ya deberías tener todo deployado
# Visita las URLs:

# Backend
curl https://tu-backend.railway.app/api/health/

# Frontend
# Abre en navegador: https://tu-frontend.vercel.app
```

### Test 2: Workflow Completo

```bash
# 1. Crear feature branch
git checkout develop
git checkout -b feature/test-deployment

# 2. Hacer un cambio pequeño
echo "# Test deployment" >> test.txt

# 3. Commit y push
git add .
git commit -m "test: verificar deployment"
git push origin feature/test-deployment

# 4. Mergear a develop (vía PR en GitHub o localmente)
git checkout develop
git merge feature/test-deployment
git push origin develop

# ⏳ Esperar que Railway Staging y Vercel Preview deplieguen automáticamente

# 5. Probar en staging
# Visitar URL de staging y verificar cambios

# 6. Si todo OK, llevar a producción
git checkout main
git merge develop
git push origin main

# ⏳ Esperar que Railway Production y Vercel Production deplieguen

# 7. Verificar en producción
# Visitar URL de producción
```

---

## 📊 Monitoreo y Mantenimiento

### Dashboards a Tener Abiertos

1. **Railway**: https://railway.app/dashboard
   - Ver deployments
   - Logs en tiempo real
   - Métricas de uso
   - Base de datos

2. **Vercel**: https://vercel.com/dashboard
   - Ver deployments
   - Analytics
   - Logs de función

3. **GitHub Actions**: https://github.com/Ing-Eduardo-E/Gesprecon/actions
   - Ver tests automáticos
   - Historial de CI/CD

### Comandos Útiles

```bash
# Ver logs en Railway (requiere Railway CLI)
railway logs

# Ver status de deployment
railway status

# Ejecutar comando en producción
railway run python manage.py createsuperuser

# Ver deployments en Vercel
vercel ls

# Ver logs de Vercel
vercel logs
```

---

## 🔥 Troubleshooting Común

### Error: "No module named 'psycopg2'"

**Solución**: Verificar que `psycopg2-binary` esté en `requirements.txt`

```bash
# En local
cd backend
pip freeze | grep psycopg2
# Debería mostrar: psycopg2-binary==2.9.11
```

### Error: "DisallowedHost"

**Solución**: Agregar el dominio a `ALLOWED_HOSTS` en Railway

```
ALLOWED_HOSTS=.railway.app,.up.railway.app,tudominio.com
```

### Error: CORS al llamar API

**Solución**: Verificar `CORS_ALLOWED_ORIGINS` en Railway

```
CORS_ALLOWED_ORIGINS=https://tu-frontend.vercel.app
```

### Frontend muestra error 404 en rutas

**Solución**: Configurar rewrites en Vercel

Crear `frontend/vercel.json`:
```json
{
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ]
}
```

### Database connection refused

**Solución**: Verificar que PostgreSQL esté arrancado en Railway y que `DATABASE_URL` esté configurada.

---

## 📞 Soporte

Si tienes problemas:

1. **Revisar logs**
   - Railway: Logs tab en el dashboard
   - Vercel: Deployments → Specific deployment → View Function Logs
   - GitHub Actions: Actions tab

2. **Revisar documentación**
   - `docs/GUIA_DEPLOYMENT_PRODUCCION.md` - Guía completa
   - `docs/WORKFLOW_VISUAL.md` - Diagramas visuales
   - `DEPLOYMENT.md` - Guía rápida

3. **Contactar al equipo**
   - Revisar issues en GitHub
   - Documentación de Railway: https://docs.railway.app
   - Documentación de Vercel: https://vercel.com/docs

---

## ✨ ¡Listo!

Una vez completados estos pasos, tendrás:

- ✅ Backend deployado en Railway con PostgreSQL
- ✅ Frontend deployado en Vercel
- ✅ Deploy automático desde GitHub
- ✅ Entorno de staging para pruebas
- ✅ CI/CD con GitHub Actions
- ✅ Branches protegidas
- ✅ Workflow documentado

**Flujo de trabajo resultante:**

```
Develop feature → Push a GitHub → Auto-test → 
Merge a develop → Deploy a staging → Probar → 
Merge a main → Deploy a production → ¡En vivo! 🎉
```

---

**¿Necesitas ayuda?** Revisa los documentos en `docs/` o contacta al equipo.

**Próximo paso:** Empezar a desarrollar features y verlas en producción automáticamente!
