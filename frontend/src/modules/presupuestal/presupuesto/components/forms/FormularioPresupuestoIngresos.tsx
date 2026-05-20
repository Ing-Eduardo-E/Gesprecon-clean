/**
 * Formulario de Presupuesto de Ingresos - REFACTORIZADO
 * Versión simplificada que usa el nuevo componente TablaPresupuestoDisponibilidad
 * Muestra valores disponibles por rubro considerando el impacto de CDPs
 */

import React from 'react'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import TablaPresupuestoDisponibilidad from './TablaPresupuestoDisponibilidad'

interface FormularioPresupuestoIngresosProps {
  onCerrar?: () => void
}

const FormularioPresupuestoIngresos: React.FC<FormularioPresupuestoIngresosProps> = ({ onCerrar }) => {
  const handleVolver = () => {
    if (onCerrar) {
      onCerrar()
    }
  }

  return (
    <TablaPresupuestoDisponibilidad 
      tipoPresupuesto={TipoPresupuesto.INGRESO}
      onVolver={handleVolver}
    />
  )
}

export default FormularioPresupuestoIngresos