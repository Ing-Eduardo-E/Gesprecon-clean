/**
 * Formulario de Presupuesto de Gastos - REFACTORIZADO
 * Versión simplificada que usa el nuevo componente TablaPresupuestoDisponibilidad
 * Muestra valores disponibles por rubro considerando el impacto de CDPs
 */

import React, { useCallback, memo } from 'react'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import TablaPresupuestoDisponibilidad from './TablaPresupuestoDisponibilidad'

interface FormularioPresupuestoGastosProps {
  onCerrar?: () => void
}

const FormularioPresupuestoGastos: React.FC<FormularioPresupuestoGastosProps> = memo(({ onCerrar }) => {
  const handleVolver = useCallback(() => {
    onCerrar?.()
  }, [onCerrar])

  return (
    <TablaPresupuestoDisponibilidad 
      tipoPresupuesto={TipoPresupuesto.GASTO}
      onVolver={handleVolver}
    />
  )
})

FormularioPresupuestoGastos.displayName = 'FormularioPresupuestoGastos'

export default FormularioPresupuestoGastos
