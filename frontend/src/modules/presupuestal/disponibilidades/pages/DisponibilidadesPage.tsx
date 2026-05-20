/**
 * Página de Disponibilidades Presupuestales sin datos mock.
 * Embebida dentro del Dashboard principal.
 */
import React from 'react'
import { useNavigate } from 'react-router-dom'
import CDPManager from './CDPManager'

export const DisponibilidadesPage: React.FC = () => {
  const navigate = useNavigate()

  // Handler para cerrar el módulo y volver al dashboard presupuestal
  const handleCerrar = () => {
    navigate('/dashboard/presupuestal')
  }

  return (
    <CDPManager onCerrar={handleCerrar} />
  )
}

export default DisponibilidadesPage
