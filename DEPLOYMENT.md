# 🚀 Guía Rápida de Deployment - Gesprecon

## TL;DR - Flujo Básico

```bash
# 1. Desarrollar feature
git checkout -b feature/mi-funcionalidad
# ... hacer cambios ...
git commit -m "feat: nueva funcionalidad"
git push

# 2. Mergear a develop y probar
git checkout develop
git merge feature/mi-funcionalidad
git push origin develop  # Auto-deploy a STAGING

# 3. Si funciona, llevar a producción
git checkout main
git merge develop
git push origin main  # Auto-deploy a PRODUCTION 🎉
```

## 📚 Documentación Completa

Ver [`docs/GUIA_DEPLOYMENT_PRODUCCION.md`](docs/GUIA_DEPLOYMENT_PRODUCCION.md) para detalles completos.

## 🌿 Estrategia de Branches

- **`main`** → Producción (Railway + Vercel)
- **`develop`** → Staging/Pruebas
- **`feature/xxx`** → Desarrollo

## ⚙️ Setup Inicial

### 1. Railway (Backend + PostgreSQL)

1. Ir a [railway.app](https://railway.app)
2. New Project → Deploy from GitHub
3. Seleccionar este repositorio
4. Add Service → PostgreSQL
5. Configurar variables de entorno (ver `.env.example`)
6. Deploy desde branch `main`

### 2. Vercel (Frontend)

1. Ir a [vercel.com](https://vercel.com)
2. Import Git Repository
3. Configurar:
   - Root Directory: `frontend`
   - Build Command: `npm run build`
   - Output Directory: `dist`
4. Variables de entorno: `VITE_API_URL=https://tu-backend.railway.app`

### 3. GitHub Actions

Ya está configurado! Los workflows se ejecutan automáticamente:
- Push a `develop` → Deploy a staging
- Push a `main` → Deploy a producción
- Pull Requests → Run tests

## 🔧 Variables de Entorno

### Backend (Railway)
```env
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=[Generate en Railway]
DATABASE_URL=[Auto-provisto por Railway]
ALLOWED_HOSTS=.railway.app
CORS_ALLOWED_ORIGINS=https://tu-frontend.vercel.app
```

### Frontend (Vercel)
```env
VITE_API_URL=https://tu-backend.railway.app
VITE_ENVIRONMENT=production
```

## 🧪 Testing Local

```bash
# Backend
cd backend
python manage.py test

# Frontend
cd frontend
npm run test
```

## 📊 Monitoreo

- **Railway Dashboard**: https://railway.app/dashboard
- **Vercel Dashboard**: https://vercel.com/dashboard
- **GitHub Actions**: https://github.com/Ing-Eduardo-E/Gesprecon/actions

## 🆘 Troubleshooting

### Backend no arranca
```bash
# Ver logs en Railway
railway logs

# O en el dashboard web
```

### Frontend no carga
1. Verificar que `VITE_API_URL` esté correcta
2. Verificar CORS en backend
3. Ver logs en Vercel

### Database connection error
1. Verificar que `DATABASE_URL` esté configurada
2. Verificar que migraciones se ejecutaron
3. Ver logs de PostgreSQL en Railway

## 🔄 Rollback

Si algo sale mal en producción:

1. En Railway Dashboard → Deployments
2. Seleccionar versión anterior
3. Click en "Redeploy"

O vía Git:
```bash
git checkout main
git revert HEAD
git push origin main
```

## 📞 Ayuda

- Ver documentación completa: `docs/GUIA_DEPLOYMENT_PRODUCCION.md`
- Ver logs: Railway/Vercel dashboards
- Contactar al equipo de desarrollo

---

**Última actualización:** 12 de diciembre de 2025
