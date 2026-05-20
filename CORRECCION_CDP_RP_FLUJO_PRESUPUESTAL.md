# Corrección Implementada: CDP vs RP - Flujo Presupuestal

**Fecha:** 12 de enero de 2026  
**Decisión:** Opción A - Solo RP afecta los saldos del rubro

---

## 🐛 Problema Detectado

El código anterior **duplicaba** los compromisos presupuestales:

```
1. CDP de $10,000 → certificar() → ejecutado += $10,000
2. RP de $10,000 → expedir() → ejecutado += $10,000
RESULTADO: ejecutado = $20,000 ❌ (DUPLICADO!)
```

---

## ✅ Solución Implementada (Opción A)

### Nuevo Flujo Correcto:

**CDP (Certificado de Disponibilidad Presupuestal):**
- ✅ Certifica que existen recursos disponibles
- ❌ **NO afecta** `ejecutado` ni `disponible` del rubro
- 📝 Solo cambia estado a CERTIFICADO

**RP (Registro Presupuestal):**
- ✅ Compromete definitivamente los recursos con un proveedor
- ✅ **SÍ afecta** `ejecutado` y `disponible` del rubro cuando se EXPIDE
- 📝 Es el único que realmente compromete recursos

### Ejemplo del Nuevo Flujo:

```
INICIO: Disponible = $100,000 | Ejecutado = $0

PASO 1: Certificar CDP de $5,000
→ NO cambia saldos
Disponible = $100,000 | Ejecutado = $0

PASO 2: Expedir RP de $4,500 usando ese CDP
→ rubro.ejecutado += $4,500
→ rubro.disponible -= $4,500
Disponible = $95,500 | Ejecutado = $4,500 ✅

PASO 3: Anular RP
→ rubro.ejecutado -= $4,500
→ rubro.disponible += $4,500
Disponible = $100,000 | Ejecutado = $0 ✅
```

---

## 📝 Archivos Modificados

### 1. `backend/apps/presupuestal/infrastructure/models/cdp/cdp_model.py`

#### `certificar()`
**ANTES:**
```python
# Afectar saldos
for detalle in self.detalles.all():
    rubro = detalle.rubro_presupuestal
    rubro.ejecutado += detalle.valor  # ❌ Afectaba saldos
    rubro.disponible -= detalle.valor
    rubro.save(update_fields=['ejecutado', 'disponible', 'updated_at'])
```

**AHORA:**
```python
# CORRECCIÓN: NO afectar saldos del rubro
# Los saldos se afectan cuando se expide el RP, no al certificar el CDP
```

#### `anular()`
**ANTES:**
```python
# Si estaba certificado, liberar saldos
if self.estado == EstadoCDP.CERTIFICADO:
    for detalle in self.detalles.all():
        rubro = detalle.rubro_presupuestal
        rubro.ejecutado -= detalle.valor  # ❌ Intentaba liberar
        rubro.disponible += detalle.valor
        rubro.save(update_fields=['ejecutado', 'disponible', 'updated_at'])
```

**AHORA:**
```python
# CORRECCIÓN: NO liberar saldos porque el CDP nunca los afectó
# Solo cambiar estado

# Validar que no haya RPs activos usando este CDP
rps_activos = RPDetalleCDP.objects.filter(
    cdp=self,
    rp__activo=True,
    rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO']
).exists()

if rps_activos:
    raise ValidationError(
        'No se puede anular este CDP porque tiene RPs activos asociados. '
        'Anule los RPs primero.'
    )
```

### 2. `backend/apps/presupuestal/infrastructure/models/rp/rp_model.py`

#### `expedir()` (SIN CAMBIOS)
✅ Ya estaba correcto - compromete recursos al expedirse

#### `anular()` (MEJORADO)
**ANTES:**
```python
# Si hay diferencias pendientes, liberarlas automáticamente
if self.valor_diferencia > 0:
    self._liberar_diferencias()
```

**AHORA:**
```python
# Si el RP estaba expedido, liberar los valores comprometidos en rubros
if self.estado == EstadoRP.EXPEDIDO:
    for detalle_rubro in self.detalles_rubro.all():
        rubro = detalle_rubro.rubro_presupuestal
        rubro.ejecutado -= detalle_rubro.valor  # ✅ Libera correctamente
        rubro.disponible += detalle_rubro.valor
        # Asegurar redondeo a 2 decimales
        rubro.ejecutado = rubro.ejecutado.quantize(Decimal('0.01'))
        rubro.disponible = rubro.disponible.quantize(Decimal('0.01'))
        rubro.save(update_fields=['ejecutado', 'disponible', 'updated_at'])

# Si hay diferencias pendientes con CDPs, liberarlas automáticamente
if self.valor_diferencia > 0:
    self._liberar_diferencias()
```

---

## 🔧 Script de Corrección

**Archivo:** `backend/corregir_saldos_rubros_cdp_rp.py`

### ¿Qué hace?
1. Recalcula el `ejecutado` de cada rubro basándose SOLO en RPs EXPEDIDOS
2. Actualiza el `disponible = presupuesto_actual - ejecutado`
3. Genera reporte detallado de las correcciones

### ¿Cómo ejecutarlo?

```bash
# Activar entorno virtual
.\.venv\Scripts\Activate.ps1

# Ejecutar script
cd backend
python corregir_saldos_rubros_cdp_rp.py
```

### Salida Esperada:
```
==================================================
CORRECCIÓN DE SALDOS PRESUPUESTALES
==================================================

ANTES: CDP y RP duplicaban el ejecutado
AHORA: Solo RP afecta el ejecutado

Total de rubros a procesar: 150
¿Desea continuar con la corrección? (s/n): s

✅ [1/150] 2.1.2.02.01.005
   Ejecutado: $10,000,000.00 → $5,000,000.00
   Disponible: $40,000,000.00 → $45,000,000.00
   Liberado: $5,000,000.00
...

==================================================
RESUMEN DE LA CORRECCIÓN
==================================================
Rubros procesados: 150
Rubros corregidos: 45
Rubros sin cambios: 105
Total liberado: $225,000,000.00

✅ Reporte generado: reporte_correccion_saldos_20260112_143025.txt
```

---

## ⚠️ IMPORTANTE: Orden de Ejecución

1. ✅ **Primero:** Hacer commit de los cambios en los modelos
2. ✅ **Segundo:** Ejecutar el script de corrección
3. ✅ **Tercero:** Verificar los reportes generados
4. ✅ **Cuarto:** Probar creación de nuevos CDPs y RPs

---

## 🧪 Validación Post-Corrección

### Test Manual:

```python
# 1. Crear y certificar CDP
cdp = CertificadoDisponibilidadPresupuestal(...)
rubro_inicial = Rubro.ejecutado  # Ej: $0
cdp.certificar(usuario)
rubro_despues_cdp = Rubro.ejecutado  # Debe ser: $0 ✅

# 2. Crear y expedir RP
rp = RegistroPresupuestal(...)
rp.expedir(usuario)
rubro_despues_rp = Rubro.ejecutado  # Debe ser: $4,500 ✅

# 3. Anular RP
rp.anular(usuario, 'motivo')
rubro_final = Rubro.ejecutado  # Debe ser: $0 ✅
```

---

## 📊 Impacto en Reportes

Los reportes existentes seguirán funcionando correctamente:
- ✅ Reporte de CDPs por Rubro
- ✅ Reporte de Disponibilidad Presupuestal
- 🆕 Nuevo Reporte de RPs por Rubro (pendiente implementar)

---

## 📚 Documentación Actualizada

- [REPORTE_RPS_POR_RUBRO_ESPECIFICACION.md](./REPORTE_RPS_POR_RUBRO_ESPECIFICACION.md)
- [CORRECCION_CDP_RP_FLUJO_PRESUPUESTAL.md](./CORRECCION_CDP_RP_FLUJO_PRESUPUESTAL.md) (este archivo)

---

## ✅ Checklist Final

- [x] Modificar CDP.certificar() - NO afectar saldos
- [x] Modificar CDP.anular() - NO liberar saldos
- [x] Mejorar RP.anular() - Liberar saldos correctamente
- [x] Crear script de corrección de saldos
- [x] Documentar cambios realizados
- [ ] Ejecutar script de corrección en base de datos
- [ ] Commit y push de cambios
- [ ] Implementar Reporte de RPs por Rubro
- [ ] Testing exhaustivo

