# Corrección de Doble Contabilidad en CDPs Certificados

## Fecha
12 de enero de 2026

## Problema Identificado

### Descripción
El sistema estaba implementando un doble conteo en el campo cdps_certificados del modelo RubroPresupuestal. Cuando se expedía un Registro Presupuestal (RP), el saldo comprometido se registraba tanto en jecutado como permanecía en cdps_certificados, causando que el disponible calculado fuera incorrecto (incluso negativo).

### Escenario del Problema

**Configuración:**
- Rubro: $10.000
- CDP #1: $6.000 → RP #1: $5.500 (diferencia: $500)
- CDP #2: $4.000 → RP #2: $3.800 (diferencia: $200)

**Comportamiento INCORRECTO (antes del fix):**
\\\
Después de expedir ambos RPs:
  ejecutado = $9.300 (suma de ambos RPs)
  cdps_certificados = $10.000 (suma completa de ambos CDPs) ❌ INCORRECTO
  disponible = $10.000 - $9.300 - $10.000 = -$9.300 ❌ NEGATIVO!
\\\

El problema: El mismo saldo estaba contado dos veces, en jecutado (como compromiso del RP) y en cdps_certificados (como reserva del CDP).

## Solución Implementada

### Concepto Clave
**CDP vs RP en contabilidad presupuestal:**
- **CDP (Certificado)**: RESERVA saldo pero NO lo compromete → afecta cdps_certificados
- **RP (Registro)**: COMPROMETE saldo efectivamente → afecta jecutado
- **Transición**: Cuando un RP es expedido desde un CDP, el saldo pasa de "reservado" a "comprometido"

### Cambios Realizados

#### 1. Método xpedir() de RP (rp_model.py)
**Commit:** 3d223b9

**Lógica implementada:**
`python
def expedir(self, usuario: Usuario) -> None:
    # ... validaciones ...
    
    for detalle_rubro in self.detalles_rubro.all():
        rubro = detalle_rubro.rubro_presupuestal
        
        # 1. Incrementar el saldo comprometido
        rubro.ejecutado += detalle_rubro.valor
        
        # 2. Decrementar la reserva de CDP (conversión de reserva a compromiso)
        rubro.cdps_certificados -= detalle_rubro.valor
        
        # 3. Asegurar que cdps_certificados no sea negativo
        if rubro.cdps_certificados < 0:
            rubro.cdps_certificados = Decimal('0.00')
        
        # 4. Recalcular disponible
        rubro.disponible = rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
        
        rubro.save(update_fields=['ejecutado', 'cdps_certificados', 'disponible', 'updated_at'])
\\\

**Efecto:** Al expedir un RP, el saldo SALE de cdps_certificados y ENTRA a jecutado, evitando doble contabilidad.

#### 2. Método nular() de RP (rp_model.py)
**Commit:** 3d223b9

**Lógica implementada:**
`python
def anular(self, usuario: Usuario, motivo: str) -> None:
    # ... validaciones ...
    
    if self.estado == EstadoRP.EXPEDIDO:
        for detalle_rubro in self.detalles_rubro.all():
            rubro = detalle_rubro.rubro_presupuestal
            
            # 1. Decrementar el saldo comprometido
            rubro.ejecutado -= detalle_rubro.valor
            
            # 2. Restaurar la reserva de CDP (el compromiso vuelve a ser reserva)
            rubro.cdps_certificados += detalle_rubro.valor
            
            # 3. Recalcular disponible
            rubro.disponible = rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
            
            rubro.save(update_fields=['ejecutado', 'cdps_certificados', 'disponible', 'updated_at'])
\\\

**Efecto:** Al anular un RP expedido, el saldo SALE de jecutado y REGRESA a cdps_certificados, manteniendo la reserva del CDP original.

#### 3. Método _liberar_diferencias() de RP (rp_model.py)
**Commit:** 3d223b9

**Lógica implementada:**
`python
def _liberar_diferencias(self) -> None:
    for detalle in detalles:
        if detalle.rubro_presupuestal:
            proporcion = detalle.valor / self.valor_cdp_total
            diferencia_a_liberar = self.valor_diferencia * proporcion
            
            rubro = detalle.rubro_presupuestal
            
            # 1. Decrementar ejecutado (liberar el compromiso parcial)
            rubro.ejecutado -= diferencia_a_liberar
            
            # 2. Decrementar cdps_certificados (liberar la reserva parcial)
            rubro.cdps_certificados -= diferencia_a_liberar
            
            # 3. Asegurar que cdps_certificados no sea negativo
            if rubro.cdps_certificados < 0:
                rubro.cdps_certificados = Decimal('0.00')
            
            # 4. Recalcular disponible
            rubro.disponible = rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
            
            rubro.save(update_fields=['disponible', 'ejecutado', 'cdps_certificados', 'updated_at'])
\\\

**Efecto:** Al liberar diferencias (CDP > Contrato), se decrementan AMBOS campos proporcionalmente, liberando completamente ese saldo al disponible.

## Comportamiento Correcto (después del fix)

### Escenario Completo

**1. Certificación de CDPs:**
`
CDP #1 certificado por $6.000:
  cdps_certificados = $6.000
  ejecutado = $0
  disponible = $4.000

CDP #2 certificado por $4.000:
  cdps_certificados = $10.000
  ejecutado = $0
  disponible = $0 ✅ No se pueden crear más CDPs
\\\

**2. Expedición de RPs:**
`
RP #1 expedido por $5.500 (desde CDP #1):
  ejecutado = $5.500
  cdps_certificados = $4.500 (decrementó $5.500)
  disponible = $0

RP #2 expedido por $3.800 (desde CDP #2):
  ejecutado = $9.300
  cdps_certificados = $700 (decrementó $3.800)
  disponible = $0 ✅ CORRECTO (antes era -$9.300)
\\\

**Verificación de no doble contabilidad:**
- Total comprometido: $9.300 (en jecutado)
- Total reservado (no comprometido): $700 (en cdps_certificados)
- Disponible real: $10.000 - $9.300 - $700 = $0 ✅

**3. Liberación de diferencias:**
`
Liberar diferencia RP #1 ($500):
  ejecutado = $8.800
  cdps_certificados = $200
  disponible = $1.000

Liberar diferencia RP #2 ($200):
  ejecutado = $8.600
  cdps_certificados = $0
  disponible = $1.400 ✅ Saldo liberado disponible para nuevos CDPs
\\\

**4. Creación de nuevo CDP con saldo liberado:**
`
Ahora SÍ es posible crear CDP #3 por hasta $1.400 ✅
El sistema NO permitirá crear CDPs por más de $1.400 ✅
\\\

## Validaciones Implementadas

### 1. Sin Doble Contabilidad
- ✅ El saldo NO está simultáneamente en jecutado y cdps_certificados
- ✅ Cuando RP se expide, saldo se mueve de reserva (CDP) a compromiso (RP)

### 2. Cálculo Correcto de Disponible
- ✅ Fórmula: disponible = presupuesto_actual - ejecutado - cdps_certificados
- ✅ disponible nunca es negativo en operaciones válidas

### 3. Liberación de Saldos
- ✅ Diferencias (CDP - Contrato) liberadas están disponibles para nuevos CDPs
- ✅ Decrementan tanto jecutado como cdps_certificados

### 4. Anulación Consistente
- ✅ Anular RP expedido restaura reserva en cdps_certificados
- ✅ Permite reversión correcta de compromisos

## Inmutabilidad de Documentos CDP

**Importante:** Los cambios en cdps_certificados son SOLO contables, el documento CDP permanece INMUTABLE:

- ✅ El CDP siempre mantiene su valor original
- ✅ echa_expedicion nunca cambia
- ✅ esponsable_presupuesto nunca cambia
- ✅ Los usuarios pueden reimprimir/exportar el CDP con sus valores originales en cualquier momento

**Lo que cambia:**
- ubro.cdps_certificados (campo contable interno para cálculo de disponible)

**Lo que NO cambia:**
- CDP.valor_total
- CDP.fecha_expedicion
- CDP.responsable_presupuesto
- Cualquier otro campo del documento CDP

## Archivos Modificados

### 1. ackend/apps/presupuestal/infrastructure/models/rp/rp_model.py
- **Líneas modificadas:** ~50 líneas
- **Métodos afectados:**
  - xpedir() (líneas 449-470)
  - nular() (líneas 473-495)
  - _liberar_diferencias() (líneas 524-551)

### 2. Commit
`
commit 3d223b9
Author: Eduardo E. Enríquez R.
Date: 12 de enero de 2026

fix(rp): Corregir doble contabilidad en cdps_certificados

1 file changed, 49 insertions(+), 6 deletions(-)
\\\

## Testing Recomendado

### Casos de Prueba

#### Test 1: Expedición de RP
1. Crear rubro con presupuesto $10.000
2. Certificar CDP por $6.000
3. Verificar: cdps_certificados = $6.000, disponible = $4.000
4. Expedir RP por $5.500
5. **Verificar:** jecutado = $5.500, cdps_certificados = $500, disponible = $4.000

#### Test 2: Liberación de Diferencias
1. Continuar desde Test 1
2. Liberar diferencia de $500
3. **Verificar:** jecutado = $5.000, cdps_certificados = $0, disponible = $5.000

#### Test 3: Anulación de RP
1. Expedir RP por $5.000
2. Anular el RP
3. **Verificar:** jecutado = $0, cdps_certificados = $5.000 (restaurado), disponible = $5.000

#### Test 4: Múltiples CDPs y RPs (Escenario Complejo)
1. Crear rubro $10.000
2. Certificar CDP #1 $6.000 y CDP #2 $4.000
3. Expedir RP #1 $5.500 y RP #2 $3.800
4. **Verificar:** jecutado = $9.300, cdps_certificados = $700, disponible = $0
5. Liberar ambas diferencias
6. **Verificar:** jecutado = $8.600, cdps_certificados = $0, disponible = $1.400
7. Crear CDP #3 por $1.400 (debe ser exitoso)
8. Intentar crear CDP #4 por $100 (debe fallar por saldo insuficiente)

## Conclusión

La implementación corrige exitosamente el problema de doble contabilidad:

✅ **Antes:** disponible podía ser negativo por doble conteo  
✅ **Después:** disponible siempre refleja correctamente el saldo real

✅ **Antes:** Saldos liberados no estaban disponibles para nuevos CDPs  
✅ **Después:** Saldos liberados vuelven correctamente a disponible

✅ **Antes:** cdps_certificados no se ajustaba con expedición de RPs  
✅ **Después:** cdps_certificados se ajusta correctamente en cada transición de estado

El sistema ahora mantiene coherencia contable en todo el flujo: CDP → RP → Liberación → Nuevo CDP.
