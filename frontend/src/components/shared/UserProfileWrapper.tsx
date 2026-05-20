/**
 * Componente wrapper para manejar las vistas de Perfil y Configuración
 * Puede ser usado en cualquier dashboard de la aplicación
 */

import React from 'react'
import { PerfilUsuario } from '@/shared/components/PerfilUsuario'
import { ConfiguracionUsuario } from '@/shared/components/ConfiguracionUsuario'

interface UserProfileWrapperProps {
  currentView: 'default' | 'profile' | 'settings'
  onClose: () => void
  children: React.ReactNode
}

export const UserProfileWrapper: React.FC<UserProfileWrapperProps> = ({
  currentView,
  onClose,
  children
}) => {
  // Renderizar vista de perfil
  if (currentView === 'profile') {
    return <PerfilUsuario onClose={onClose} />
  }

  // Renderizar vista de configuración
  if (currentView === 'settings') {
    return <ConfiguracionUsuario onClose={onClose} />
  }

  // Renderizar contenido por defecto (children)
  return <>{children}</>
}
