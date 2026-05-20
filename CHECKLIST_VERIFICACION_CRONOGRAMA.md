# Checklist de Verificación - Integración Cronograma OP

## ✅ Completado

### Backend
- [x] Modelo CronogramaPago tiene campo `obligacion_id`
- [x] Migración 0023 aplicada correctamente
- [x] Endpoint `/cuotas-disponibles/` creado
- [x] Filtro de cuotas optimizado (obligacion_id__isnull)
- [x] Soporte para estados PENDIENTE y PLANIFICADO
- [x] Servidor Django corriendo en puerto 8000
- [x] RP-2025-0001 tiene 12 cuotas en DB

### Frontend  
- [x] Hook useRPDisponibles carga vigencia 2025
- [x] Hook implementa paginación multi-página
- [x] Carga correcta de 108 RPs
- [x] Servicio rpService.obtenerCuotasDisponibles() implementado
- [x] Componente SelectorCuotaCronograma creado
- [x] Props correctas en FormularioObligacion
- [x] Eliminada carga manual duplicada de cuotas
- [x] Sin errores de compilación TypeScript

### Documentación
- [x] RESUMEN_OPTIMIZACION_CUOTAS.md creado
- [x] TRABAJO_EN_CURSO_CRONOGRAMA_OP.md creado
- [x] DIAGRAMAS_CRONOGRAMA_OP.md creado
- [x] Commits con mensajes descriptivos

---

## ⏳ Pendiente de Verificación

### Verificación Visual (Browser)

#### Paso 1: Carga Inicial
- [ ] Abrir navegador en módulo de Obligaciones
- [ ] Refrescar página (Ctrl+F5)
- [ ] Verificar que no hay errores en consola
- [ ] Verificar que aparece botón "Crear desde RP"

#### Paso 2: Listado de RPs
- [ ] Click en "Crear desde RP"
- [ ] Verificar que aparece modal/página con listado
- [ ] Verificar que muestra 108 RPs
- [ ] Verificar que son de vigencia 2025
- [ ] Buscar RP-2025-0001 en la lista
- [ ] Verificar datos: Beneficiario "EDUARDO EUDORO ENRÍQUEZ RAMOS"

#### Paso 3: Selector de Cuotas
- [ ] Seleccionar RP-2025-0001
- [ ] Verificar que aparece sección "Cronograma de Pagos"
- [ ] Contar que aparecen 12 cuotas
- [ ] Verificar que cada cuota muestra:
  - [ ] Número de cuota (1-12)
  - [ ] Valor: $1,600,000
  - [ ] Fecha programada
  - [ ] Estado (PLANIFICADO)
  - [ ] Indicador de vencida (si aplica)

#### Paso 4: Selección de Cuota
- [ ] Seleccionar "Cuota 3"
- [ ] Verificar que radio button se marca
- [ ] Verificar que campo "Valor" se llena con $1,600,000
- [ ] Verificar que "Período Causación Inicio" es marzo 2025
- [ ] Verificar que no hay errores en consola

#### Paso 5: Cambio de Selección
- [ ] Cambiar a "Cuota 5"
- [ ] Verificar que valores se actualizan
- [ ] Cambiar a "Cuota 1"
- [ ] Verificar que valores se actualizan
- [ ] Volver a "Cuota 3"

#### Paso 6: Cambio de RP
- [ ] Seleccionar otro RP del listado
- [ ] Verificar que selector de cuotas se actualiza
- [ ] Verificar que cuota seleccionada se limpia
- [ ] Volver a RP-2025-0001
- [ ] Verificar que aparecen nuevamente las 12 cuotas

---

## 🧪 Pruebas Funcionales

### Caso 1: Crear OP desde Cuota (Happy Path)
- [ ] Seleccionar RP-2025-0001
- [ ] Seleccionar Cuota 3
- [ ] Completar concepto: "Pago mensual marzo 2025"
- [ ] Click en "Crear Obligación"
- [ ] Verificar mensaje de éxito
- [ ] Verificar que se redirige a detalle de OP
- [ ] Verificar en detalle que muestra:
  - [ ] Valor: $1,600,000
  - [ ] Período: marzo 2025
  - [ ] Cuota vinculada: Cuota 3 de RP-2025-0001

### Caso 2: Verificar Vinculación en Base de Datos
```sql
-- Verificar OP creada
SELECT * FROM presupuestal_obligacion_presupuestal 
WHERE rp_id = 588 
ORDER BY created_at DESC LIMIT 1;

-- Verificar cuota actualizada
SELECT id, numero_cuota, estado, obligacion_id 
FROM presupuestal_cronograma_pago 
WHERE rp_id = 588 AND numero_cuota = 3;

-- Resultado esperado:
-- estado = 'OP_GENERADA'
-- obligacion_id = [ID de la OP recién creada]
```
- [ ] Estado de cuota es 'OP_GENERADA'
- [ ] obligacion_id apunta a la OP creada
- [ ] fecha_generacion_op está registrada

### Caso 3: Cuota Ya No Aparece en Selector
- [ ] Volver al formulario "Crear desde RP"
- [ ] Seleccionar RP-2025-0001
- [ ] Verificar que solo aparecen 11 cuotas
- [ ] Verificar que Cuota 3 NO está en la lista
- [ ] Verificar que otras cuotas sí están disponibles

### Caso 4: RP Sin Cronograma
- [ ] Buscar un RP sin cronograma definido
- [ ] Seleccionarlo
- [ ] Verificar mensaje: "Este RP no tiene cronograma de pagos"
- [ ] Verificar que permite crear OP manualmente
- [ ] Verificar que campo valor está editable

### Caso 5: RP Con Todas las Cuotas Usadas
- [ ] Crear OPs para todas las cuotas de un RP
- [ ] Intentar seleccionar ese RP nuevamente
- [ ] Verificar mensaje: "No hay cuotas disponibles"
- [ ] Verificar que no permite crear más OPs desde cronograma

### Caso 6: Validaciones de Formulario
- [ ] Seleccionar RP y cuota
- [ ] Dejar concepto vacío
- [ ] Click en Submit
- [ ] Verificar mensaje de error en concepto
- [ ] Completar concepto
- [ ] Cambiar valor a mayor que el disponible
- [ ] Verificar error de validación
- [ ] Restaurar valor correcto
- [ ] Submit exitoso

---

## 🔍 Debugging (Si hay errores)

### Error: No aparecen cuotas
**Verificar en consola del navegador:**
```javascript
// Debe mostrar 12 cuotas
console.log('Cuotas disponibles:', cuotasDisponibles.length)
```

**Verificar en Network tab:**
- [ ] Request a `/cuotas-disponibles/` se ejecuta
- [ ] Response status es 200
- [ ] Response tiene `cuotas_disponibles: [...]`
- [ ] Array tiene 12 elementos

**Verificar en Backend (Django shell):**
```python
from apps.presupuestal.infrastructure.models import RegistroPresupuestal
rp = RegistroPresupuestal.objects.get(id=588)
cuotas = rp.cronograma_pagos.filter(
    obligacion_id__isnull=True,
    estado__in=['PENDIENTE', 'PLANIFICADO']
)
print(f"Cuotas: {cuotas.count()}")  # Debe ser 12
```

### Error: TypeError en onSeleccionarCuota
- [ ] Verificar que FormularioObligacion pasa `onSeleccionarCuota`
- [ ] Verificar que SelectorCuotaCronograma recibe la prop
- [ ] Verificar que no hay typos en nombres de props

### Error: Valores no se auto-llenan
- [ ] Verificar que `cuotaSeleccionada` no es null
- [ ] Verificar useEffect en FormularioCrearDesdeRP
- [ ] Verificar que form.setValue() se ejecuta
- [ ] Revisar logs en consola

---

## 📊 Métricas de Éxito

### Performance
- [ ] Carga de 108 RPs < 2 segundos
- [ ] Carga de cuotas < 500ms
- [ ] Sin múltiples re-renders innecesarios
- [ ] Máximo 3 queries al backend por operación

### UX
- [ ] Flujo intuitivo (no requiere instrucciones)
- [ ] Feedback visual en cada acción
- [ ] Loading states visibles
- [ ] Errores claros y accionables

### Calidad de Código
- [ ] 0 errores TypeScript
- [ ] 0 warnings en consola
- [ ] 0 memory leaks
- [ ] Componentes < 400 líneas

---

## 🐛 Bugs Conocidos (Para documentar si aparecen)

### Bug Template
```markdown
**ID**: BUG-001
**Título**: [Descripción breve]
**Severidad**: [ ] Crítico [ ] Alto [ ] Medio [ ] Bajo
**Pasos para reproducir**:
1. 
2. 
3. 

**Comportamiento esperado**:

**Comportamiento actual**:

**Logs/Screenshots**:

**Archivos afectados**:
- 

**Solución propuesta**:
```

---

## ✅ Sign-Off

### Developer
- [ ] Código completado
- [ ] Pruebas unitarias pasadas
- [ ] Sin errores de lint
- [ ] Documentación actualizada

### QA
- [ ] Todas las pruebas funcionales pasadas
- [ ] Casos edge verificados
- [ ] Performance aceptable
- [ ] UX validada

### Product Owner
- [ ] Funcionalidad cumple requerimientos
- [ ] Aceptado para producción

---

**Fecha de Verificación**: _____________
**Verificado por**: _____________
**Resultado**: [ ] ✅ Aprobado [ ] ❌ Requiere correcciones

## Notas adicionales:
_____________________________________________________________
_____________________________________________________________
