# 📊 Workflow Visual - Gesprecon Deployment

## 🌳 Estructura de Branches

```
┌─────────────────────────────────────────────────────────────────┐
│                         REPOSITORIO GIT                          │
└─────────────────────────────────────────────────────────────────┘

main (producción) ━━━━━━━━━━━━━━━━━━━━━●━━━━━━━━━━━━━━━━━━━━━━━━━━
                                       ↑ merge cuando funciona      
                                       │                            
develop (staging)  ━━━━━━━━━━━━━━━●━━━┘━━●━━●━━━━━━━━━━━━━━━━━━━
                                 ↑     ↑  ↑ merge features        
                                 │     │  │                        
feature/login     ━━━●━━●━━━━━━━━┘     │  │                        
                                       │  │                        
feature/reportes  ━━━━━━━●━━●━━━━━━━━━┘  │                        
                                          │                        
feature/dashboard ━━━━━━━━━●━━●━━━━━━━━━━┘                        
```

## 🚀 Flujo de Deployment Automático

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│              │     │              │     │              │
│   DEVELOP    │────▶│   STAGING    │────▶│  PRODUCTION  │
│   (local)    │     │  (Railway +  │     │  (Railway +  │
│              │     │   Vercel)    │     │   Vercel)    │
└──────────────┘     └──────────────┘     └──────────────┘
      │                     │                     │
      │ push to develop     │ push to main        │
      │                     │                     │
      ▼                     ▼                     ▼
┌─────────────────────────────────────────────────────────┐
│           GITHUB ACTIONS (CI/CD)                         │
│                                                          │
│  ✓ Run tests                                             │
│  ✓ Build backend                                         │
│  ✓ Build frontend                                        │
│  ✓ Deploy to environment                                 │
└─────────────────────────────────────────────────────────┘
```

## 🔄 Ciclo de Desarrollo Típico

```
DÍA 1 - Desarrollo
═══════════════════

Developer local       Git                    GitHub
────────────────      ───                    ──────
                       
1. git checkout -b     │                        
   feature/nueva       │                        
                       │                        
2. Hacer cambios      │                        
   Commit frecuentes  │                        
                       │                        
3. git push origin ───▶│───────────────────▶   feature/nueva
   feature/nueva       │                        │
                       │                        │
4. Crear PR ───────────│────────────────────────┘
   feature → develop   │                        
                       │                        

DÍA 2 - Testing en Staging
═════════════════════════════

Developer             Git                    Railway/Vercel
────────               ───                    ──────────────

5. Review PR          │                        
   Aprobar merge      │                        
                      │                        
6. git merge ─────────▶│                        
   develop            │                        
                      │                        
7. git push origin ───▶│────────────────────▶  🚀 AUTO-DEPLOY
   develop            │                        a STAGING
                      │                        │
8. Probar en ─────────│────────────────────────┘
   staging URL        │                        
   (https://staging)  │                        


DÍA 3 - Producción
═══════════════════

Developer             Git                    Railway/Vercel
────────               ───                    ──────────────

9. Todo OK en         │                        
   staging            │                        
                      │                        
10. git checkout ─────▶│                        
    main              │                        
                      │                        
11. git merge ────────▶│                        
    develop           │                        
                      │                        
12. git push origin ──▶│────────────────────▶  🚀 AUTO-DEPLOY
    main              │                        a PRODUCTION
                      │                        │
13. Usuarios ven ─────│────────────────────────┘
    cambios           │                        
    (https://app.com) │                        
```

## 🏗️ Arquitectura de Deployment

```
┌─────────────────────────────────────────────────────────────────┐
│                         GITHUB REPO                              │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                      │
│  │  main    │  │ develop  │  │ feature  │                      │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘                      │
└───────┼─────────────┼─────────────┼────────────────────────────┘
        │             │             │                              
        │             │             └──▶ Local development          
        │             │                                            
        │             └──────────────────┐                         
        │                                │                         
        ▼                                ▼                         
┌───────────────┐              ┌───────────────┐                  
│   RAILWAY     │              │   RAILWAY     │                  
│  (Production) │              │   (Staging)   │                  
│               │              │               │                  
│ ┌───────────┐ │              │ ┌───────────┐ │                  
│ │  Backend  │ │              │ │  Backend  │ │                  
│ │  Django   │ │              │ │  Django   │ │                  
│ └─────┬─────┘ │              │ └─────┬─────┘ │                  
│       │       │              │       │       │                  
│ ┌─────▼─────┐ │              │ ┌─────▼─────┐ │                  
│ │PostgreSQL │ │              │ │PostgreSQL │ │                  
│ └───────────┘ │              │ └───────────┘ │                  
└───────┬───────┘              └───────┬───────┘                  
        │                              │                          
        │ API                          │ API                      
        │                              │                          
        ▼                              ▼                          
┌───────────────┐              ┌───────────────┐                  
│    VERCEL     │              │    VERCEL     │                  
│  (Production) │              │   (Preview)   │                  
│               │              │               │                  
│ ┌───────────┐ │              │ ┌───────────┐ │                  
│ │ Frontend  │ │              │ │ Frontend  │ │                  
│ │Vite+React │ │              │ │Vite+React │ │                  
│ └───────────┘ │              │ └───────────┘ │                  
└───────┬───────┘              └───────┬───────┘                  
        │                              │                          
        ▼                              ▼                          
  👥 Usuarios                    👨‍💻 Developers                      
  (app.com)                      (preview.com)                    
```

## 📋 Checklist Visual

```
ANTES DE MERGEAR A MAIN
═══════════════════════

Feature Branch:
  ✓ [ ] Código funciona localmente
  ✓ [ ] Tests pasan
  ✓ [ ] Sin errores de lint
  ✓ [ ] Commit messages descriptivos

Develop Branch (Staging):
  ✓ [ ] Merged desde feature
  ✓ [ ] Deployed automáticamente
  ✓ [ ] Probado en staging
  ✓ [ ] Sin errores en logs
  ✓ [ ] Aprobado por equipo

Main Branch (Production):
  ✓ [ ] Merged desde develop
  ✓ [ ] GitHub Actions pasan
  ✓ [ ] Deploy exitoso
  ✓ [ ] Verificación post-deploy
  ✓ [ ] Monitoreo activo
```

## 🎯 URLs de Referencia Rápida

```
┌────────────────────────────────────────────────────────┐
│                    ENTORNO LOCAL                        │
├────────────────────────────────────────────────────────┤
│ Backend:   http://localhost:8000                       │
│ Frontend:  http://localhost:5173                       │
│ Admin:     http://localhost:8000/admin                 │
│ API Docs:  http://localhost:8000/api/docs              │
└────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────┐
│                   ENTORNO STAGING                       │
├────────────────────────────────────────────────────────┤
│ Backend:   https://gesprecon-staging.railway.app       │
│ Frontend:  https://gesprecon-staging.vercel.app        │
│ Admin:     https://gesprecon-staging.railway.app/admin │
│ API Docs:  https://gesprecon-staging.railway.app/docs  │
└────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────┐
│                 ENTORNO PRODUCTION                      │
├────────────────────────────────────────────────────────┤
│ Backend:   https://gesprecon.railway.app               │
│ Frontend:  https://app.gesprecon.com                   │
│ Admin:     https://gesprecon.railway.app/admin         │
│ API Docs:  https://gesprecon.railway.app/docs          │
└────────────────────────────────────────────────────────┘
```

## 🔥 Comandos Más Usados

```bash
# CREAR NUEVA FEATURE
git checkout develop
git pull origin develop
git checkout -b feature/mi-feature

# DESARROLLO
git add .
git commit -m "feat: descripción"
git push origin feature/mi-feature

# MERGEAR A STAGING
git checkout develop
git merge feature/mi-feature
git push origin develop
# ⏳ Esperar auto-deploy
# 🧪 Probar en staging

# LLEVAR A PRODUCCIÓN
git checkout main
git merge develop
git push origin main
# ⏳ Esperar auto-deploy
# 🎉 En producción!

# VER ESTADO
git status
git log --oneline --graph --all

# ROLLBACK RÁPIDO
git checkout main
git revert HEAD
git push origin main
```

## ⚠️ Reglas de Oro

```
1. NUNCA hacer push directo a main
   └─▶ Siempre pasar por develop primero

2. NUNCA mergear si tests fallan
   └─▶ GitHub Actions debe estar verde ✓

3. SIEMPRE probar en staging primero
   └─▶ Validar todo antes de producción

4. SIEMPRE hacer commits descriptivos
   └─▶ feat:, fix:, docs:, chore:, etc.

5. NUNCA commitear archivos .env
   └─▶ Solo .env.example

6. SIEMPRE revisar logs después de deploy
   └─▶ Railway y Vercel dashboards
```

---

**Este workflow te permite:**
- ✅ Desarrollar localmente sin afectar producción
- ✅ Probar en staging antes de llevar a producción
- ✅ Deploy automático con cada push
- ✅ Rollback fácil si algo sale mal
- ✅ Trabajo en equipo sin conflictos
- ✅ Historial completo de cambios

**Última actualización:** 12 de diciembre de 2025
