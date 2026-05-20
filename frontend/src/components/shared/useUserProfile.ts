/**
 * Hook compartido para manejar el perfil y configuración de usuario
 * Puede ser usado en cualquier dashboard o componente de la aplicación
 */

import { useState } from 'react'

type UserView = 'default' | 'profile' | 'settings'

export const useUserProfile = () => {
  const [currentView, setCurrentView] = useState<UserView>('default')

  const showProfile = () => setCurrentView('profile')
  const showSettings = () => setCurrentView('settings')
  const closeProfile = () => setCurrentView('default')

  return {
    currentView,
    showProfile,
    showSettings,
    closeProfile,
    isProfileOpen: currentView === 'profile',
    isSettingsOpen: currentView === 'settings'
  }
}
