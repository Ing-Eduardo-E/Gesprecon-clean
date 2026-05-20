/**
 * Componente de Configuración de Días Laborales
 * Permite al Admin General configurar qué días trabaja la empresa
 * para ajuste automático de cronogramas de pago
 */

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Input } from '@/components/ui/input'
import { Calendar, Save, AlertCircle, Info } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { logger } from '@/utils/logger'

// Tipos
type DiasLaboralesData = Record<string, boolean>

interface DiasLaboralesConfigProps {
  tipoHorario: string
  diasLaborales: DiasLaboralesData
  ajustarPagosPrimerosDias: boolean
  diaLimitePagoMes: number
  onSave: (data: {
    tipo_horario: string
    dias_laborales: DiasLaboralesData
    ajustar_pagos_primeros_dias: boolean
    dia_limite_pago_mes: number
  }) => Promise<void>
  loading?: boolean
}

// Configuraciones predefinidas
const HORARIOS_PREDEFINIDOS = {
  LUN_VIE: {
    label: 'Lunes a Viernes',
    config: {
      lunes: true,
      martes: true,
      miercoles: true,
      jueves: true,
      viernes: true,
      sabado: false,
      domingo: false,
    }
  },
  LUN_SAB: {
    label: 'Lunes a Sábados',
    config: {
      lunes: true,
      martes: true,
      miercoles: true,
      jueves: true,
      viernes: true,
      sabado: true,
      domingo: false,
    }
  },
  MAR_SAB: {
    label: 'Martes a Sábados',
    config: {
      lunes: false,
      martes: true,
      miercoles: true,
      jueves: true,
      viernes: true,
      sabado: true,
      domingo: false,
    }
  },
  PERSONALIZADO: {
    label: 'Personalizado',
    config: {
      lunes: true,
      martes: true,
      miercoles: true,
      jueves: true,
      viernes: true,
      sabado: false,
      domingo: false,
    }
  }
}

const DIAS_SEMANA = [
  { key: 'lunes', label: 'Lunes', emoji: '📅' },
  { key: 'martes', label: 'Martes', emoji: '📅' },
  { key: 'miercoles', label: 'Miércoles', emoji: '📅' },
  { key: 'jueves', label: 'Jueves', emoji: '📅' },
  { key: 'viernes', label: 'Viernes', emoji: '📅' },
  { key: 'sabado', label: 'Sábado', emoji: '📆' },
  { key: 'domingo', label: 'Domingo', emoji: '⛪' },
]

export function DiasLaboralesConfig({
  tipoHorario: tipoHorarioInicial,
  diasLaborales: diasLaboralesIniciales,
  ajustarPagosPrimerosDias: ajustarInicial,
  diaLimitePagoMes: diaLimiteInicial,
  onSave,
  loading = false
}: DiasLaboralesConfigProps) {
  const [tipoHorario, setTipoHorario] = useState(tipoHorarioInicial || 'LUN_VIE')
  const [diasLaborales, setDiasLaborales] = useState<DiasLaboralesData>(
    diasLaboralesIniciales && Object.keys(diasLaboralesIniciales).length > 0
      ? diasLaboralesIniciales
      : HORARIOS_PREDEFINIDOS.LUN_VIE.config
  )
  const [ajustarPagosPrimerosDias, setAjustarPagosPrimerosDias] = useState(ajustarInicial ?? true)
  const [diaLimitePagoMes, setDiaLimitePagoMes] = useState(diaLimiteInicial || 28)
  const [hasChanges, setHasChanges] = useState(false)

  // Detectar cambios
  useEffect(() => {
    const cambiosDetectados = 
      tipoHorario !== tipoHorarioInicial ||
      ajustarPagosPrimerosDias !== ajustarInicial ||
      diaLimitePagoMes !== diaLimiteInicial ||
      JSON.stringify(diasLaborales) !== JSON.stringify(diasLaboralesIniciales)
    
    setHasChanges(cambiosDetectados)
  }, [tipoHorario, diasLaborales, ajustarPagosPrimerosDias, diaLimitePagoMes, tipoHorarioInicial, diasLaboralesIniciales, ajustarInicial, diaLimiteInicial])

  // Manejar cambio de tipo de horario
  const handleTipoHorarioChange = (nuevoTipo: string) => {
    setTipoHorario(nuevoTipo)
    if (nuevoTipo !== 'PERSONALIZADO') {
      const config = HORARIOS_PREDEFINIDOS[nuevoTipo as keyof typeof HORARIOS_PREDEFINIDOS].config
      setDiasLaborales(config)
    }
  }

  // Manejar cambio de día individual
  const handleDiaChange = (dia: string, checked: boolean) => {
    setDiasLaborales(prev => ({
      ...prev,
      [dia]: checked
    }))
    // Si cambia manualmente, cambiar a PERSONALIZADO
    if (tipoHorario !== 'PERSONALIZADO') {
      setTipoHorario('PERSONALIZADO')
    }
  }

  // Manejar guardado
  const handleSave = async () => {
    try {
      await onSave({
        tipo_horario: tipoHorario,
        dias_laborales: diasLaborales,
        ajustar_pagos_primeros_dias: ajustarPagosPrimerosDias,
        dia_limite_pago_mes: diaLimitePagoMes
      })
      setHasChanges(false)
    } catch (error) {
      logger.error('Error al guardar configuración:', error)
    }
  }

  // Contar días laborales
  const diasLaboralesCount = Object.values(diasLaborales).filter(Boolean).length

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base font-semibold flex items-center gap-2">
          <Calendar className="h-5 w-5 text-blue-600" />
          Configuración de Días Laborales
        </CardTitle>
        <CardDescription>
          Configure los días de trabajo de su empresa para ajustar automáticamente 
          las fechas de pago en los cronogramas de RPs
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Tipo de horario predefinido */}
        <div className="space-y-2">
          <Label htmlFor="tipo-horario" className="text-sm font-medium">
            Tipo de Horario Laboral
          </Label>
          <Select value={tipoHorario} onValueChange={handleTipoHorarioChange}>
            <SelectTrigger id="tipo-horario">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {Object.entries(HORARIOS_PREDEFINIDOS).map(([key, { label }]) => (
                <SelectItem key={key} value={key}>
                  {label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <p className="text-xs text-gray-500">
            Seleccione un horario predefinido o personalice los días manualmente
          </p>
        </div>

        {/* Días laborales individuales */}
        <div className="space-y-3">
          <Label className="text-sm font-medium">
            Días Laborales ({diasLaboralesCount} días)
          </Label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-gray-50 p-4 rounded-lg">
            {DIAS_SEMANA.map(({ key, label, emoji }) => (
              <div key={key} className="flex items-center justify-between p-2 bg-white rounded border">
                <Label htmlFor={`dia-${key}`} className="flex items-center gap-2 cursor-pointer">
                  <span className="text-lg">{emoji}</span>
                  <span className="text-sm font-medium">{label}</span>
                </Label>
                <Switch
                  id={`dia-${key}`}
                  checked={Boolean(diasLaborales[key])}
                  onCheckedChange={(checked) => handleDiaChange(key, checked)}
                />
              </div>
            ))}
          </div>
        </div>

        {/* Configuración de ajuste de pagos */}
        <div className="space-y-4 pt-4 border-t">
          <div className="flex items-start gap-3">
            <Switch
              id="ajustar-primeros-dias"
              checked={ajustarPagosPrimerosDias}
              onCheckedChange={setAjustarPagosPrimerosDias}
            />
            <div className="flex-1">
              <Label htmlFor="ajustar-primeros-dias" className="cursor-pointer text-sm font-medium">
                Ajustar pagos si contrato firmado en primeros 5 días del mes
              </Label>
              <p className="text-xs text-gray-500 mt-1">
                Si el contrato se firma entre el día 1 y 5 del mes, el primer pago 
                se ajustará para realizarse antes del fin de ese mismo mes
              </p>
            </div>
          </div>

          {/* Día límite de pago */}
          <div className="space-y-2">
            <Label htmlFor="dia-limite" className="text-sm font-medium">
              Día Límite para Pago en el Mes
            </Label>
            <Input
              id="dia-limite"
              type="number"
              min={1}
              max={31}
              value={diaLimitePagoMes}
              onChange={(e) => setDiaLimitePagoMes(parseInt(e.target.value) || 28)}
              className="w-32"
            />
            <p className="text-xs text-gray-500">
              Día máximo del mes para programar pagos (recomendado: 28 para evitar problemas con febrero)
            </p>
          </div>
        </div>

        {/* Información adicional */}
        <Alert className="bg-blue-50 border-blue-200">
          <Info className="h-4 w-4 text-blue-600" />
          <AlertDescription className="text-sm text-blue-900">
            <strong>¿Cómo funciona?</strong>
            <ul className="list-disc list-inside mt-2 space-y-1">
              <li>Las fechas de pago se ajustarán automáticamente a días laborales</li>
              <li>Si una fecha cae en día no laboral, se moverá al siguiente día hábil</li>
              <li>Los festivos colombianos también se evitarán automáticamente</li>
            </ul>
          </AlertDescription>
        </Alert>

        {/* Botón de guardar */}
        <div className="flex items-center justify-between pt-4 border-t">
          <div className="text-xs text-gray-500">
            {hasChanges ? (
              <span className="flex items-center gap-1 text-amber-600">
                <AlertCircle className="h-3 w-3" />
                Hay cambios sin guardar
              </span>
            ) : (
              <span className="flex items-center gap-1 text-green-600">
                ✓ Configuración guardada
              </span>
            )}
          </div>
          <Button
            onClick={handleSave}
            disabled={!hasChanges || loading}
            className="gap-2"
          >
            <Save className="h-4 w-4" />
            {loading ? 'Guardando...' : 'Guardar Configuración'}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

export default DiasLaboralesConfig
