# 📋 CHECKLIST DE DESPLIEGUE - GESPRECON
## Guía Rápida de Referencia

**Fecha del Despliegue:** _________________  
**Ejecutado por:** _________________  
**Hora de Inicio:** _________________

---

## ✅ PRE-DESPLIEGUE

### Preparación (30-45 min)
- [ ] Backup de base de datos creado y guardado
- [ ] Git status: working tree clean
- [ ] Branch develop actualizado con origin
- [ ] Pull Request creado y revisado
- [ ] Todos los tests backend pasan
- [ ] Build de producción frontend exitoso
- [ ] Variables de entorno verificadas (Railway + Vercel)
- [ ] Equipo notificado del despliegue
- [ ] Plan de rollback revisado y entendido

---

## 🔀 MERGE

### Fusión a Master (10-15 min)
```bash
# 1. Cambiar a master
git checkout master
git pull origin master --ff-only

# 2. Merge desde develop
git merge develop --no-ff -m "chore: Release - Integrate develop into master"

# 3. Verificar
git log --oneline --graph -5

# 4. Push a producción (ESTO ACTIVA DESPLIEGUE AUTOMÁTICO)
git push origin master
```

- [ ] Checkout a master exitoso
- [ ] Pull de master exitoso
- [ ] Merge sin conflictos
- [ ] Push completado

**HORA DEL PUSH:** _________________

---

## 🚀 MONITOREO DE DESPLIEGUE

### Railway - Backend (10-20 min)
**URL Dashboard:** https://railway.app/dashboard

- [ ] Build inició correctamente (Status: Building)
- [ ] Build completado sin errores
- [ ] Migraciones ejecutadas exitosamente
- [ ] Servicio arrancó (Status: Active)
- [ ] Health check pasa: `Invoke-WebRequest -Uri "https://tu-backend.railway.app/api/health/"`
- [ ] No hay errores críticos en logs

**HORA ACTIVE:** _________________

### Vercel - Frontend (5-10 min)
**URL Dashboard:** https://vercel.com/dashboard

- [ ] Build de Vite completado
- [ ] Assets desplegados (Status: Ready)
- [ ] Frontend accesible en producción
- [ ] No hay errores en browser console

**HORA READY:** _________________

---

## ✅ VERIFICACIÓN POST-DESPLIEGUE

### Tests Funcionales (20-30 min)

#### CRÍTICOS (Deben pasar SÍ o SÍ)
- [ ] Login con credenciales válidas
- [ ] Dashboard principal carga
- [ ] Listado de CDPs carga y pagina
- [ ] Crear CDP de prueba
- [ ] Certificar CDP
- [ ] Verificar fecha_expedicion se preserva
- [ ] Módulo de Nómina carga (NUEVO)
- [ ] Módulo de OP carga (NUEVO)
- [ ] Módulo de Pagos carga (NUEVO)

#### IMPORTANTES
- [ ] Crear RP de prueba
- [ ] Crear beneficiario de prueba
- [ ] Modificación presupuestal: fechas correctas
- [ ] Generación de reportes básicos

### Monitoreo de Logs
- [ ] Backend logs: sin errores críticos
- [ ] Frontend logs: sin errores de network
- [ ] Database: queries funcionando
- [ ] Performance: response times < 3s

---

## 🎯 DECISIÓN

**¿Despliegue Exitoso?**

- [ ] ✅ **SÍ** - Todas las verificaciones pasaron
  - Continuar a: Cierre del Despliegue
  
- [ ] ❌ **NO** - Problemas críticos detectados
  - Continuar a: Plan de Rollback

---

## 🔄 ROLLBACK (Solo si es necesario)

### Indicadores de Rollback Requerido
- [ ] Backend no responde después de 5 minutos
- [ ] Errores 500 generalizados
- [ ] Pérdida de funcionalidad crítica
- [ ] Corrupción de datos

### Procedimiento de Rollback

#### Git Revert
```bash
# 1. Identificar merge commit
git log --oneline -5

# 2. Revertir (reemplazar abc1234 con SHA real)
git revert -m 1 abc1234

# 3. Push
git push origin master
```

- [ ] Git revert ejecutado
- [ ] Push completado

**HORA ROLLBACK:** _________________

#### Railway Rollback
1. Railway Dashboard → Backend → Deployments
2. Deployment anterior → (⋮) → Rollback
3. Confirmar

- [ ] Rollback de Railway completado
- [ ] Backend responde correctamente

#### Vercel Rollback
1. Vercel Dashboard → Deployments
2. Deployment anterior → (...) → Promote to Production
3. Confirmar

- [ ] Rollback de Vercel completado
- [ ] Frontend responde correctamente

#### Restaurar DB (si es necesario)
```bash
railway run python manage.py loaddata backup_[fecha].json
```

- [ ] Base de datos restaurada
- [ ] Datos verificados

---

## 📝 CIERRE DEL DESPLIEGUE

### Post-Despliegue Exitoso
- [ ] Sincronizar develop con master
  ```bash
  git checkout develop
  git merge master --ff-only
  git push origin develop
  ```
- [ ] Comunicar éxito al equipo
- [ ] Actualizar documentación de versión
- [ ] Archivar backup

### Post-Rollback
- [ ] Comunicar rollback al equipo
- [ ] Crear postmortem document
- [ ] Identificar root cause
- [ ] Planificar correcciones
- [ ] Agendar nuevo intento

---

## 📊 MÉTRICAS FINALES

**Tiempos:**
- Inicio: _________________
- Push a master: _________________
- Backend Active: _________________
- Frontend Ready: _________________
- Verificación completa: _________________
- Fin: _________________

**TIEMPO TOTAL:** _________________

**Resultado Final:**
- [ ] ✅ Éxito
- [ ] ⚠️ Éxito con issues menores
- [ ] ❌ Rollback ejecutado

**Notas / Incidencias:**
_________________________________________________________________
_________________________________________________________________
_________________________________________________________________
_________________________________________________________________

---

## 📞 CONTACTOS DE EMERGENCIA

**Desarrollador Principal:**
- Nombre: _________________
- Contacto: _________________

**DevOps/Infraestructura:**
- Nombre: _________________
- Contacto: _________________

**Product Owner:**
- Nombre: _________________
- Contacto: _________________

---

## 🔗 ENLACES RÁPIDOS

- GitHub Repo: https://github.com/Ing-Eduardo-E/Gesprecon
- Railway Dashboard: https://railway.app/dashboard
- Vercel Dashboard: https://vercel.com/dashboard
- Documentación Completa: PLAN_DESPLIEGUE_PRODUCCION.md

---

**FIRMA DEL EJECUTOR:**

___________________ Fecha: __________ Hora: __________

---

**NOTAS IMPORTANTES:**
1. Este checklist debe ser impreso y completado durante el despliegue
2. Guardar copia física y digital después del despliegue
3. Usar como referencia para postmortem o auditorías
4. Actualizar plantilla basado en lecciones aprendidas

---

**FIN DEL CHECKLIST**
