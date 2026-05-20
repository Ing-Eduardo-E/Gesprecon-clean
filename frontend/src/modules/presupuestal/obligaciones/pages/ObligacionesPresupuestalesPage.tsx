/**
 * Página principal para gestión de Obligaciones Presupuestales (OP)
 *
 * IMPORTANTE: Las OPs NO manejan descuentos/retenciones.
 * Los descuentos se procesan posteriormente en los Comprobantes de Pago.
 * Las OPs solo registran el valor bruto de la obligación contractual.
 */
import { memo, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { X, Info } from 'lucide-react'
import { cn } from '@/lib/utils'
import { getWorkflowColors, getMetricColors } from '@/lib/module-colors'

import ObligacionesModule from '../components/ObligacionesModule'

/* ── Colores semánticos (estables entre renders) ────────────────────── */
const opColors = getWorkflowColors('op')
const infoColors = getMetricColors('info')

/* ── Tarjeta informativa (componente estático extraído) ─────────────── */
const InfoBanner = memo(function InfoBanner() {
  return (
    <Card
      className={cn(
        'transition-colors',
        infoColors.iconBg,
        'border',
        infoColors.badge.split(' ').filter(c => c.startsWith('border') || c.startsWith('dark:border')).join(' '),
      )}
    >
      <div className="flex items-start gap-3 p-4">
        <div
          className={cn(
            'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0',
            infoColors.iconBg,
          )}
        >
          <Info className={cn('w-4 h-4', infoColors.icon)} />
        </div>
        <div className="flex-1">
          <p className="text-sm font-medium text-pres-text transition-colors">
            Información importante sobre descuentos
          </p>
          <p className="text-xs text-pres-text-secondary mt-1 transition-colors">
            Las OPs solo registran el valor bruto de la obligación. Los descuentos
            y retenciones se procesarán posteriormente en los Comprobantes de Pago.
          </p>
        </div>
      </div>
    </Card>
  )
})

/* ── Página principal ───────────────────────────────────────────────── */
export const ObligacionesPresupuestalesPage: React.FC = memo(function ObligacionesPresupuestalesPage() {
  const navigate = useNavigate()

  const handleCerrar = useCallback(() => {
    navigate('/dashboard/presupuestal')
  }, [navigate])

  return (
    <div className="min-h-screen bg-pres-bg transition-colors">
      <div className="space-y-4 p-6">
        {/* Header con estilo estándar */}
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <span className={cn('pres-code transition-colors', opColors.icon)}>
              [SYSTEM:PRESUPUESTAL:OP]
            </span>
            <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
              OBLIGACIONES PRESUPUESTALES
            </h1>
            <p className="pres-description text-pres-text-secondary transition-colors">
              Gestión integral de obligaciones presupuestales — Tercer paso del ciclo presupuestal
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={handleCerrar}
            className={cn(
              'h-9 w-9 p-0 flex-shrink-0 transition-all',
              'hover:bg-red-50 dark:hover:bg-red-900/20',
              'hover:border-red-300 dark:hover:border-red-700',
            )}
            title="Volver al dashboard presupuestal"
          >
            <X className="h-4 w-4 text-pres-text-secondary" />
          </Button>
        </div>

        {/* Nota informativa */}
        <InfoBanner />

        {/* Módulo de obligaciones completo */}
        <ObligacionesModule />
      </div>
    </div>
  )
})
