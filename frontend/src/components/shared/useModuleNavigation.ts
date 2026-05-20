/**
 * Hook compartido para navegación entre módulos
 * Proporciona funcionalidad para detectar si estamos en un módulo y regresar al selector
 */

import { useNavigate, useLocation } from 'react-router-dom'

export const useModuleNavigation = () => {
  const navigate = useNavigate()
  const location = useLocation()

  // Detectar si estamos dentro de un módulo específico
  const isInModule = location.pathname.startsWith('/dashboard/') && location.pathname !== '/dashboard'

  // Función para regresar al selector de módulos
  const backToModules = () => {
    navigate('/dashboard')
  }

  // Función para navegar a un módulo específico
  const navigateToModule = (modulePath: string) => {
    navigate(/dashboard/)
  }

  return {
    isInModule,
    backToModules,
    navigateToModule,
    currentPath: location.pathname
  }
}
