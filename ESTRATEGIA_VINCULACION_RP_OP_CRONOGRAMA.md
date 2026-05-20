# ESTRATEGIA DE VINCULACIÓN: CRONOGRAMA DE PAGOS RP → OBLIGACIONES PRESUPUESTALES

**Sistema:** GESPRECON - Gestión Presupuestal Colombiana  
**Módulo:** Presupuestal → Registros (RP) → Obligaciones (OP)  
**Fecha Análisis:** 13 de enero de 2026  
**Estado:** Propuesta Técnica para Implementación

---

## I. ANÁLISIS DEL CÓDIGO FUENTE ACTUAL

### 1.1. Estructura del Cronograma de Pagos en RP

#### Backend (Django) - Modelo CronogramaPago
**Ubicación:** `backend/apps/presupuestal/infrastructure/models/rp/rp_detalle_model.py`

`python
class CronogramaPago(models.Model):
    # Relación con RP
    rp = models.ForeignKey('RegistroPresupuestal', related_name='cronograma_pagos')
    
    # Información de la cuota
    numero_cuota = models.PositiveIntegerField()
    valor_cuota = models.DecimalField(max_digits=18, decimal_places=2)
    porcentaje_cuota = models.DecimalField(max_digits=5, decimal_places=2)
    descripcion = models.TextField(blank=True, null=True)
    
    # Fechas
    fecha_pago_programada = models.DateField()
    fecha_pago_real = models.DateField(blank=True, null=True)
    
    # Estado
    estado = models.CharField(
        max_length=20,
        choices=EstadoCronograma.choices,
        default=EstadoCronograma.PLANIFICADO
    )
    
    # ⚠️ CAMPO ACTUAL: Referencia lazy a OP (sin ForeignKey real)
    obligacion_id = models.BigIntegerField(null=True, blank=True)
`

**🔍 HALLAZGO CRÍTICO #1:**
- El cronograma **NO tiene relación formal (ForeignKey)** con ObligacionPresupuestal
- Usa un campo obligacion_id como BigIntegerField (referencia manual)
- No hay integridad referencial entre cronograma y OPs

#### Frontend (TypeScript) - Interfaz CronogramaPago
**Ubicación:** `frontend/src/modules/presupuestal/registros/types/rp.types.ts`

`	ypescript
export interface CronogramaPago {
  id: string
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  concepto: string  // 'ANTICIPO', 'CUOTA_1', 'SALDO_FINAL', etc.
  descripcion?: string
  porcentaje: number
  requisitos?: string[]
  estado: 'PENDIENTE' | 'OP_GENERADA' | 'PP_GENERADA' | 'CE_GENERADO' | 'PAGADA'
  
  // Referencias a documentos generados
  op_id?: number  // ⚠️ Opcional, no se usa actualmente
  pp_id?: number
  ce_id?: number
}
`

**🔍 HALLAZGO CRÍTICO #2:**
- La interfaz frontend **SÍ contempla** op_id, pp_id, ce_id
- Estados del cronograma incluyen trazabilidad del flujo completo
- Pero actualmente estos campos **NO se están utilizando**

### 1.2. Generación del Cronograma

#### Lógica de Generación Inteligente
**Ubicación:** `frontend/src/utils/diasLaborales.utils.ts`

La función generarCronogramaInteligente() crea cuotas basándose en:

1. **Parámetros de entrada:**
   - alorTotal: Valor del contrato
   - plazoMeses: Duración en meses
   - echaInicio: Fecha inicial del contrato
   - modalidadPago: MENSUAL, QUINCENAL, SEMANAL, UNICO
   - 	ieneAnticipo: boolean
   - alorAnticipo: monto del anticipo
   - configDiasLaborales: Días hábiles de la empresa

2. **Algoritmo de distribución:**
   `	ypescript
   // Ejemplo: Contrato de 12 millones a 6 meses con anticipo del 20%
   
   Anticipo: 2,400,000 (20%)
   Saldo: 9,600,000 (80%)
   
   Cuotas generadas:
   - Cuota 0 (Anticipo): 2,400,000 → Fecha: inicio contrato
   - Cuota 1: 1,600,000 → Fecha: fin mes 1 (ajustada a día hábil)
   - Cuota 2: 1,600,000 → Fecha: fin mes 2 (ajustada a día hábil)
   - ...
   - Cuota 6: 1,600,000 → Fecha: fin mes 6 (ajustada a día hábil)
   `

3. **Ajuste de fechas a días laborales:**
   - Evita fines de semana
   - Evita festivos colombianos (usando calendario oficial)
   - Respeta rango de días de pago configurado por empresa (ej: 25-30 del mes)

**🔍 HALLAZGO CRÍTICO #3:**
- El cronograma se genera automáticamente en la **creación del RP**
- Las fechas son **editables manualmente** por el usuario (ver CronogramDisplay.tsx)
- El cronograma define **CUÁNDO** se debe generar cada OP, no si se debe generar

### 1.3. Modelo Actual de Obligación Presupuestal (OP)

#### Backend - Modelo ObligacionPresupuestal
**Ubicación:** `backend/apps/presupuestal/infrastructure/models/op/op_model.py`

`python
class ObligacionPresupuestal(models.Model):
    # Relación con RP (OBLIGATORIA)
    rp = models.ForeignKey(
        RegistroPresupuestal,
        on_delete=models.PROTECT,
        related_name='obligaciones'
    )
    
    # ⚠️ NO HAY RELACIÓN CON CRONOGRAMA
    # Falta vincular a cuota específica
    
    # Documento soporte
    documento_tipo = models.CharField(max_length=50)
    documento_numero = models.CharField(max_length=50)
    documento_fecha = models.DateField()
    
    # Valor
    valor_total = models.DecimalField(max_digits=18, decimal_places=2)
`

**🔍 HALLAZGO CRÍTICO #4:**
- OP solo se relaciona con el RP completo
- **NO tiene referencia** a la cuota del cronograma que origina la obligación
- Imposible rastrear: "Esta OP corresponde a la Cuota N del cronograma"

---

## II. ESTRATEGIA DE VINCULACIÓN PROPUESTA

### 2.1. Objetivo General

Implementar una vinculación bidireccional entre el **Cronograma de Pagos del RP** y las **Obligaciones Presupuestales** que permita:

1. ✅ Seleccionar cuotas del cronograma al crear una OP
2. ✅ Heredar automáticamente fechas sugeridas del cronograma
3. ✅ Permitir modificación manual de fechas si es necesario
4. ✅ Mantener trazabilidad completa: RP → Cuota → OP → PP → CE
5. ✅ Validar que el valor de la OP no exceda el valor de la cuota
6. ✅ Actualizar estado del cronograma al generar documentos

### 2.2. Cambios en el Backend (Django)

#### CAMBIO #1: Agregar relación formal CronogramaPago ↔ ObligacionPresupuestal

**Archivo:** `backend/apps/presupuestal/infrastructure/models/rp/rp_detalle_model.py`

`python
class CronogramaPago(models.Model):
    # ... campos existentes ...
    
    # ❌ ELIMINAR: obligacion_id (BigIntegerField)
    # ✅ AGREGAR: Relación formal con OP
    obligacion = models.OneToOneField(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cuota_cronograma',
        verbose_name='Obligación Asociada',
        help_text='Obligación presupuestal generada para esta cuota'
    )
    
    # ✅ AGREGAR: Estado más descriptivo
    estado = models.CharField(
        max_length=20,
        choices=[
            ('PENDIENTE', 'Pendiente de Generar OP'),
            ('OP_GENERADA', 'OP Generada'),
            ('PAGADA', 'Pagada'),
            ('VENCIDA', 'Vencida sin OP'),
            ('ANULADA', 'Anulada')
        ],
        default='PENDIENTE'
    )
    
    # ✅ AGREGAR: Metadatos útiles
    fecha_generacion_op = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha Generación OP'
    )
    
    class Meta:
        unique_together = ['rp', 'numero_cuota']
        ordering = ['rp', 'numero_cuota']
`

#### CAMBIO #2: Agregar relación en ObligacionPresupuestal

**Archivo:** `backend/apps/presupuestal/infrastructure/models/op/op_model.py`

`python
class ObligacionPresupuestal(models.Model):
    # ... campos existentes ...
    
    # ✅ AGREGAR: Relación con cuota del cronograma (OPCIONAL)
    cuota_cronograma = models.ForeignKey(
        'presupuestal.CronogramaPago',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='obligacion_generada',
        verbose_name='Cuota del Cronograma',
        help_text='Cuota del cronograma que origina esta obligación (si aplica)'
    )
    
    # ✅ VALIDACIÓN: Si hay cuota, validar coherencia de valores
    def clean(self):
        super().clean()
        if self.cuota_cronograma:
            # Validar que el valor de la OP no exceda la cuota
            if self.valor_total > self.cuota_cronograma.valor_cuota:
                raise ValidationError(
                    f'El valor de la OP ({self.valor_total}) excede el valor '
                    f'de la cuota del cronograma ({self.cuota_cronograma.valor_cuota})'
                )
            
            # Validar que la cuota no tenga ya una OP asociada
            if self.cuota_cronograma.obligacion and self.cuota_cronograma.obligacion != self:
                raise ValidationError(
                    f'La cuota {self.cuota_cronograma.numero_cuota} ya tiene '
                    f'una OP asociada: {self.cuota_cronograma.obligacion.numero_op}'
                )
`

#### CAMBIO #3: Endpoint para obtener cuotas disponibles

**Archivo:** `backend/apps/presupuestal/presentation/api/rp/views.py`

`python
class RegistroPresupuestalViewSet(viewsets.ModelViewSet):
    
    @action(detail=True, methods=['get'], url_path='cuotas-disponibles')
    def cuotas_disponibles(self, request, pk=None):
        """
        Obtener cuotas del cronograma disponibles para generar OP
        
        GET /api/v1/registros-presupuestales/{id}/cuotas-disponibles/
        
        Retorna solo cuotas en estado PENDIENTE (sin OP generada)
        """
        rp = self.get_object()
        
        cuotas_pendientes = rp.cronograma_pagos.filter(
            estado='PENDIENTE',
            obligacion__isnull=True
        ).order_by('numero_cuota')
        
        data = []
        for cuota in cuotas_pendientes:
            # Calcular si está vencida
            hoy = timezone.now().date()
            esta_vencida = cuota.fecha_pago_programada < hoy
            
            data.append({
                'id': cuota.id,
                'numero_cuota': cuota.numero_cuota,
                'descripcion': cuota.descripcion or f'Cuota {cuota.numero_cuota}',
                'valor_cuota': float(cuota.valor_cuota),
                'porcentaje_cuota': float(cuota.porcentaje_cuota),
                'fecha_pago_programada': cuota.fecha_pago_programada.isoformat(),
                'fecha_sugerida': cuota.fecha_pago_programada.isoformat(),
                'estado': cuota.estado,
                'esta_vencida': esta_vencida,
                'dias_vencimiento': (hoy - cuota.fecha_pago_programada).days if esta_vencida else 0
            })
        
        return Response({
            'success': True,
            'count': len(data),
            'cuotas_disponibles': data,
            'rp_numero': rp.numero_rp,
            'rp_valor': float(rp.valor_contrato)
        })
`

#### CAMBIO #4: Actualizar servicio de creación de OP

**Archivo:** `backend/apps/presupuestal/application/services/op_service.py`

`python
class ObligacionPresupuestalService:
    
    def crear_op(self, dto: CrearOPDTO, usuario: Usuario) -> ObligacionPresupuestal:
        rp = RegistroPresupuestal.objects.get(id=dto.rp_id)
        
        # ✅ NUEVO: Si viene cuota_cronograma_id, vincular
        cuota_cronograma = None
        if dto.cuota_cronograma_id:
            cuota_cronograma = CronogramaPago.objects.get(
                id=dto.cuota_cronograma_id,
                rp=rp
            )
            
            # Validar que la cuota no tenga OP
            if cuota_cronograma.obligacion:
                raise ValidationError(
                    f'La cuota {cuota_cronograma.numero_cuota} ya tiene una OP asociada'
                )
            
            # Validar valor no exceda cuota
            if dto.valor_total > cuota_cronograma.valor_cuota:
                raise ValidationError(
                    f'El valor de la OP no puede exceder el valor de la cuota '
                    f'({cuota_cronograma.valor_cuota})'
                )
        
        # Crear OP
        op = ObligacionPresupuestal.objects.create(
            rp=rp,
            cuota_cronograma=cuota_cronograma,  # ✅ Vincular cuota
            valor_total=dto.valor_total,
            # ... demás campos
        )
        
        # ✅ NUEVO: Actualizar estado del cronograma
        if cuota_cronograma:
            cuota_cronograma.estado = 'OP_GENERADA'
            cuota_cronograma.obligacion = op
            cuota_cronograma.fecha_generacion_op = timezone.now()
            cuota_cronograma.save()
        
        return op
`

### 2.3. Cambios en el Frontend (React/TypeScript)

#### CAMBIO #5: Nuevo componente SelectorCuotaCronograma

**Archivo:** `frontend/src/modules/presupuestal/obligaciones/components/SelectorCuotaCronograma.tsx`

`	ypescript
import React, { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Calendar, DollarSign, Clock, AlertTriangle } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { rpService } from '../../registros/services/rpService'
import { formatearFechaColombiana } from '@/utils/fechas.utils'

interface CuotaDisponible {
  id: number
  numero_cuota: number
  descripcion: string
  valor_cuota: number
  porcentaje_cuota: number
  fecha_pago_programada: string
  fecha_sugerida: string
  estado: string
  esta_vencida: boolean
  dias_vencimiento: number
}

interface SelectorCuotaCronogramaProps {
  rpId: number
  onSeleccionarCuota: (cuota: CuotaDisponible | null) => void
  cuotaSeleccionadaId?: number
}

export const SelectorCuotaCronograma: React.FC<SelectorCuotaCronogramaProps> = ({
  rpId,
  onSeleccionarCuota,
  cuotaSeleccionadaId
}) => {
  const [cuotaSeleccionada, setCuotaSeleccionada] = useState<number | null>(
    cuotaSeleccionadaId || null
  )
  
  // Obtener cuotas disponibles del RP
  const { data: response, isLoading, error } = useQuery({
    queryKey: ['rp-cuotas-disponibles', rpId],
    queryFn: () => rpService.obtenerCuotasDisponibles(rpId),
    enabled: !!rpId
  })
  
  const cuotasDisponibles = response?.cuotas_disponibles || []
  const tieneCronograma = cuotasDisponibles.length > 0
  
  useEffect(() => {
    if (cuotaSeleccionada !== null) {
      const cuota = cuotasDisponibles.find(c => c.id === cuotaSeleccionada)
      onSeleccionarCuota(cuota || null)
    } else {
      onSeleccionarCuota(null)
    }
  }, [cuotaSeleccionada, cuotasDisponibles, onSeleccionarCuota])
  
  if (isLoading) {
    return (
      <Card className=\"bg-blue-50 border-blue-200\">
        <CardContent className=\"p-4\">
          <p className=\"text-sm text-blue-700\">Cargando cronograma...</p>
        </CardContent>
      </Card>
    )
  }
  
  if (!tieneCronograma) {
    return (
      <Card className=\"bg-gray-50 border-gray-200\">
        <CardHeader>
          <CardTitle className=\"text-sm\">Cronograma de Pagos</CardTitle>
        </CardHeader>
        <CardContent>
          <Alert>
            <AlertDescription>
              Este RP no tiene cronograma de pagos definido. 
              La OP se generará con fecha manual.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    )
  }
  
  return (
    <Card className=\"bg-blue-50 border-blue-200\">
      <CardHeader>
        <CardTitle className=\"text-sm flex items-center gap-2\">
          <Calendar className=\"h-4 w-4\" />
          Seleccionar Cuota del Cronograma
        </CardTitle>
        <p className=\"text-xs text-gray-600 mt-1\">
          {cuotasDisponibles.length} cuota(s) disponible(s) para obligar
        </p>
      </CardHeader>
      <CardContent className=\"space-y-3\">
        <RadioGroup
          value={cuotaSeleccionada?.toString() || ''}
          onValueChange={(value) => {
            setCuotaSeleccionada(value ? parseInt(value) : null)
          }}
        >
          {cuotasDisponibles.map((cuota) => (
            <div
              key={cuota.id}
              className={
                \"flex items-start space-x-3 p-3 rounded-lg border-2 transition-all \" +
                (cuota.esta_vencida
                  ? 'bg-red-50 border-red-200'
                  : 'bg-white border-gray-200 hover:border-blue-300')
              }
            >
              <RadioGroupItem
                value={cuota.id.toString()}
                id={cuota-}
                className=\"mt-1\"
              />
              <Label
                htmlFor={cuota-}
                className=\"flex-1 cursor-pointer\"
              >
                <div className=\"space-y-1\">
                  <div className=\"flex items-center justify-between\">
                    <span className=\"font-semibold text-sm\">
                      {cuota.descripcion}
                    </span>
                    {cuota.esta_vencida && (
                      <span className=\"text-xs text-red-600 flex items-center gap-1\">
                        <AlertTriangle className=\"h-3 w-3\" />
                        Vencida ({cuota.dias_vencimiento} días)
                      </span>
                    )}
                  </div>
                  
                  <div className=\"grid grid-cols-2 gap-2 text-xs text-gray-600\">
                    <div className=\"flex items-center gap-1\">
                      <DollarSign className=\"h-3 w-3\" />
                      <span>
                        {new Intl.NumberFormat('es-CO', {
                          style: 'currency',
                          currency: 'COP',
                          minimumFractionDigits: 0
                        }).format(cuota.valor_cuota)}
                      </span>
                    </div>
                    
                    <div className=\"flex items-center gap-1\">
                      <Clock className=\"h-3 w-3\" />
                      <span>
                        {formatearFechaColombiana(cuota.fecha_pago_programada)}
                      </span>
                    </div>
                  </div>
                </div>
              </Label>
            </div>
          ))}
        </RadioGroup>
        
        {/* Opción de OP sin cronograma (opcional) */}
        <div className=\"pt-3 border-t border-gray-300\">
          <div className=\"flex items-start space-x-3 p-3 rounded-lg border-2 bg-white border-gray-200 hover:border-blue-300\">
            <RadioGroupItem
              value=\"\"
              id=\"cuota-manual\"
              className=\"mt-1\"
              onClick={() => setCuotaSeleccionada(null)}
            />
            <Label htmlFor=\"cuota-manual\" className=\"flex-1 cursor-pointer\">
              <div className=\"space-y-1\">
                <span className=\"font-semibold text-sm\">
                  💡 Generar OP sin vincular a cuota específica
                </span>
                <p className=\"text-xs text-gray-600\">
                  Útil para ajustes o pagos extraordinarios no contemplados en el cronograma
                </p>
              </div>
            </Label>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
`

#### CAMBIO #6: Actualizar CrearOPForm para integrar selector

**Archivo:** `frontend/src/modules/presupuestal/obligaciones/components/forms/CrearOPForm.tsx`

`	ypescript
// Agregar al inicio del formulario (después de selección de RP)

import { SelectorCuotaCronograma } from '../SelectorCuotaCronograma'

export const CrearOPForm: React.FC<CrearOPFormProps> = ({...}) => {
  const [cuotaSeleccionada, setCuotaSeleccionada] = useState<CuotaDisponible | null>(null)
  
  // ... código existente ...
  
  // ✅ NUEVO: Actualizar valores cuando se selecciona cuota
  useEffect(() => {
    if (cuotaSeleccionada) {
      // Heredar valores de la cuota
      setValue('valor_total', cuotaSeleccionada.valor_cuota)
      setValue('documento_fecha', cuotaSeleccionada.fecha_sugerida)
      setValue('documento_concepto', cuotaSeleccionada.descripcion)
    }
  }, [cuotaSeleccionada, setValue])
  
  return (
    <div className=\"space-y-6\">
      {/* ... Header existente ... */}
      
      <form onSubmit={handleSubmit(onSubmit)} className=\"space-y-6\">
        {/* ... Selección de RP ... */}
        
        {/* ✅ NUEVO: Selector de cuota del cronograma */}
        {selectedRP && (
          <SelectorCuotaCronograma
            rpId={selectedRP.id}
            onSeleccionarCuota={setCuotaSeleccionada}
          />
        )}
        
        {/* Mostrar información de la cuota seleccionada */}
        {cuotaSeleccionada && (
          <Card className=\"bg-green-50 border-green-200\">
            <CardContent className=\"p-4\">
              <p className=\"text-sm font-semibold text-green-900 mb-2\">
                ✅ Cuota Seleccionada: {cuotaSeleccionada.descripcion}
              </p>
              <div className=\"grid grid-cols-3 gap-2 text-sm text-green-800\">
                <div>
                  <span className=\"font-medium\">Valor Sugerido:</span>
                  <br />
                  {new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP' }).format(cuotaSeleccionada.valor_cuota)}
                </div>
                <div>
                  <span className=\"font-medium\">Fecha Sugerida:</span>
                  <br />
                  {formatearFechaColombiana(cuotaSeleccionada.fecha_sugerida)}
                </div>
                <div>
                  <span className=\"font-medium\">Porcentaje:</span>
                  <br />
                  {cuotaSeleccionada.porcentaje_cuota.toFixed(2)}%
                </div>
              </div>
              <p className=\"text-xs text-green-700 mt-2\">
                💡 Puedes modificar estos valores manualmente si es necesario
              </p>
            </CardContent>
          </Card>
        )}
        
        {/* ... Resto del formulario (permite edición manual) ... */}
      </form>
    </div>
  )
}
`

#### CAMBIO #7: Actualizar DTO de creación de OP

**Archivo:** `frontend/src/modules/presupuestal/obligaciones/types/op.types.ts`

`	ypescript
export interface CrearOPDTO {
  rp_id: number
  
  // ✅ NUEVO: ID de cuota del cronograma (opcional)
  cuota_cronograma_id?: number
  
  documento_tipo: string
  documento_numero: string
  documento_fecha: string
  documento_valor: number
  documento_concepto: string
  objeto_obligacion: string
  beneficiario: string
  beneficiario_nit: string
  valor_total: number
  observaciones?: string
}
`

#### CAMBIO #8: Servicio para obtener cuotas disponibles

**Archivo:** `frontend/src/modules/presupuestal/registros/services/rpService.ts`

`	ypescript
class RPService {
  // ... métodos existentes ...
  
  /**
   * Obtener cuotas disponibles del cronograma para generar OP
   */
  async obtenerCuotasDisponibles(rpId: number): Promise<{
    success: boolean
    count: number
    cuotas_disponibles: CuotaDisponible[]
    rp_numero: string
    rp_valor: number
  }> {
    const response = await api.get(
      ${this.baseURL}//cuotas-disponibles/
    )
    return response.data
  }
}
`

---

## III. FLUJO DE USUARIO PROPUESTO

### 3.1. Escenario 1: Crear OP Vinculada a Cuota

**PASO 1:** Usuario accede a "Crear Obligación Presupuestal"

**PASO 2:** Selecciona el RP origen
`
┌───────────────────────────────────────────────────────────┐
│ Seleccionar Registro Presupuestal                         │
├───────────────────────────────────────────────────────────┤
│ [Dropdown] RP-2026-0152 - Prestación de servicios         │
│            Valor: ,000,000 - Beneficiario: Juan Pérez  │
└───────────────────────────────────────────────────────────┘
`

**PASO 3:** Sistema muestra cronograma de cuotas disponibles
`
┌───────────────────────────────────────────────────────────┐
│ 📅 Seleccionar Cuota del Cronograma                       │
│    2 cuota(s) disponible(s) para obligar                  │
├───────────────────────────────────────────────────────────┤
│ ◉ Cuota 1 - Anticipo                    ⚠️ Vencida (5 días)│
│   💵 ,400,000   🕐 10 de enero 2026                     │
│                                                            │
│ ○ Cuota 2 - Primera mensualidad                           │
│   💵 ,600,000   🕐 28 de febrero 2026                   │
│                                                            │
│ ─────────────────────────────────────────────────────────  │
│ ○ 💡 Generar OP sin vincular a cuota específica           │
│    Útil para ajustes o pagos extraordinarios              │
└───────────────────────────────────────────────────────────┘
`

**PASO 4:** Usuario selecciona Cuota 1 (Anticipo)

**PASO 5:** Sistema auto-completa campos:
`
✅ Cuota Seleccionada: Cuota 1 - Anticipo
   Valor Sugerido: ,400,000
   Fecha Sugerida: 10 de enero 2026
   Porcentaje: 20.00%
   
💡 Puedes modificar estos valores manualmente si es necesario
`

**PASO 6:** Usuario puede:
- ✅ Aceptar valores sugeridos
- ✏️ Modificar manualmente (ej: cambiar fecha a 15 de enero)
- ✏️ Ajustar valor (ej: pago parcial de ,000,000 en lugar de ,400,000)

**PASO 7:** Usuario completa documento soporte y confirma

**PASO 8:** Sistema crea OP y actualiza cronograma:
`
Estado del Cronograma ANTES:
┌─────────┬─────────────────────────┬──────────────┬────────────┐
│ Cuota   │ Descripción             │ Estado       │ OP         │
├─────────┼─────────────────────────┼──────────────┼────────────┤
│ Cuota 1 │ Anticipo                │ PENDIENTE    │ -          │
│ Cuota 2 │ Primera mensualidad     │ PENDIENTE    │ -          │
└─────────┴─────────────────────────┴──────────────┴────────────┘

Estado del Cronograma DESPUÉS:
┌─────────┬─────────────────────────┬──────────────┬────────────┐
│ Cuota   │ Descripción             │ Estado       │ OP         │
├─────────┼─────────────────────────┼──────────────┼────────────┤
│ Cuota 1 │ Anticipo                │ OP_GENERADA  │ OP-2026-001│ ✅
│ Cuota 2 │ Primera mensualidad     │ PENDIENTE    │ -          │
└─────────┴─────────────────────────┴──────────────┴────────────┘
`

### 3.2. Escenario 2: Crear OP sin Vincular a Cronograma

Usuario selecciona la opción "Generar OP sin vincular a cuota específica"
→ Formulario funciona como actualmente (sin restricciones)
→ Útil para: pagos extraordinarios, ajustes, complementos

---

## IV. VALIDACIONES Y CONTROLES

### 4.1. Validaciones Backend

`python
# Validación 1: Cuota no puede tener más de una OP
if cuota.obligacion:
    raise ValidationError('Esta cuota ya tiene una OP asociada')

# Validación 2: Valor de OP no excede valor de cuota
if op.valor_total > cuota.valor_cuota:
    raise ValidationError('Valor de OP excede valor de cuota')

# Validación 3: Cuota pertenece al RP seleccionado
if cuota.rp_id != op.rp_id:
    raise ValidationError('La cuota no pertenece al RP seleccionado')

# Validación 4: Estado de la cuota permite crear OP
if cuota.estado != 'PENDIENTE':
    raise ValidationError('La cuota no está disponible para generar OP')
`

### 4.2. Validaciones Frontend

`	ypescript
// Validación 1: Mostrar solo cuotas disponibles
const cuotasDisponibles = cronograma.filter(c => 
  c.estado === 'PENDIENTE' && !c.op_id
)

// Validación 2: Advertir sobre cuotas vencidas
if (cuota.esta_vencida) {
  mostrarAdvertencia(Esta cuota está vencida por  días)
}

// Validación 3: Sugerir valor pero permitir edición
valorSugerido = cuota.valor_cuota
valorActual = formulario.valor_total

if (valorActual > valorSugerido) {
  mostrarAdvertencia('El valor ingresado excede la cuota. ¿Desea continuar?')
}
`

### 4.3. Reglas de Negocio

1. **Orden Sugerido:** El sistema sugiere generar OPs en orden secuencial (Cuota 1, luego 2, etc.)
2. **Pagos Parciales:** Permitido - Se puede generar OP por valor menor a la cuota
3. **Pagos Múltiples:** NO permitido - Una cuota solo puede tener UNA OP
4. **Cuotas Saltadas:** Permitido - Se puede generar OP de Cuota 3 sin haber generado Cuota 2
5. **Edición de Fechas:** Permitido - El usuario puede modificar la fecha sugerida

---

## V. IMPACTO Y BENEFICIOS

### 5.1. Trazabilidad Completa

`
ANTES:
RP-2026-0152 
  ├─ OP-2026-001 (??) → ¿De qué cuota viene?
  └─ OP-2026-002 (??) → ¿De qué cuota viene?

DESPUÉS:
RP-2026-0152 
  ├─ Cronograma:
  │   ├─ Cuota 1 (Anticipo) → OP-2026-001 ✅
  │   ├─ Cuota 2 (Mes 1)    → OP-2026-002 ✅
  │   └─ Cuota 3 (Mes 2)    → PENDIENTE ⏳
`

### 5.2. Control de Ejecución

**Dashboard de seguimiento:**
`
RP-2026-0152 - Prestación de Servicios
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Progreso: ██████████░░░░░░░░░░ 50%

6 cuotas programadas
3 cuotas obligadas (OP generadas)
2 cuotas pagadas
1 cuota vencida sin OP ⚠️
`

### 5.3. Auditoría

`sql
-- Consulta: OPs pendientes por cuota vencida
SELECT 
  rp.numero_rp,
  c.numero_cuota,
  c.descripcion,
  c.fecha_pago_programada,
  DATEDIFF(CURDATE(), c.fecha_pago_programada) AS dias_vencido
FROM cronograma_pago c
JOIN registro_presupuestal rp ON c.rp_id = rp.id
WHERE c.estado = 'PENDIENTE' 
  AND c.fecha_pago_programada < CURDATE()
ORDER BY dias_vencido DESC;
`

---

## VI. PLAN DE IMPLEMENTACIÓN

### Fase 1: Backend (2-3 días)
- [ ] Migración: Agregar campo cuota_cronograma a ObligacionPresupuestal
- [ ] Migración: Modificar campo obligacion_id a obligacion (ForeignKey) en CronogramaPago
- [ ] Endpoint: GET /api/v1/registros-presupuestales/{id}/cuotas-disponibles/
- [ ] Servicio: Actualizar crear_op() para vincular cuota
- [ ] Validaciones: Implementar reglas de negocio
- [ ] Tests: Casos de prueba

### Fase 2: Frontend (3-4 días)
- [ ] Componente: SelectorCuotaCronograma.tsx
- [ ] Actualizar: CrearOPForm.tsx para integrar selector
- [ ] Servicio: Agregar obtenerCuotasDisponibles() en rpService
- [ ] DTO: Agregar cuota_cronograma_id a CrearOPDTO
- [ ] Validaciones: Advertencias de valor y fecha
- [ ] UX: Mejoras visuales (cuotas vencidas, valores sugeridos)

### Fase 3: Visualización (2 días)
- [ ] Vista: Cronograma con estado de OPs generadas
- [ ] Dashboard: Indicadores de cuotas pendientes
- [ ] Alertas: Notificaciones de cuotas vencidas sin OP

### Fase 4: Testing y Documentación (1-2 días)
- [ ] Pruebas de integración
- [ ] Casos de uso documentados
- [ ] Manual de usuario
- [ ] Capacitación

**TIEMPO TOTAL ESTIMADO:** 8-11 días

---

## VII. CONCLUSIONES

### ✅ Ventajas de la Estrategia Propuesta

1. **Trazabilidad Perfecta:** Cada OP queda vinculada a su cuota específica
2. **Flexibilidad:** Permite creación manual de OPs sin cronograma
3. **Sugerencias Inteligentes:** Heredar valores y fechas del cronograma
4. **Control de Ejecución:** Visibilidad completa del avance contractual
5. **Auditoría:** Detección automática de cuotas vencidas sin obligar
6. **Compatibilidad:** No rompe funcionalidad existente (vinculación opcional)

### ⚠️ Consideraciones

1. **Migración de Datos:** OPs existentes no tendrán cuota vinculada (NULL)
2. **Capacitación:** Usuarios deben entender el nuevo flujo
3. **Performance:** Agregar índices en relaciones nuevas
4. **Retrocompatibilidad:** Mantener opción de crear OP sin cronograma

---

**Estado:** ✅ Estrategia Lista para Implementación  
**Aprobación Requerida:** SI  
**Riesgo:** BAJO (cambios incrementales, no breaking)

