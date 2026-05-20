/**
 * Hook personalizado para gestionar tutoriales con Driver.js
 * Sistema GESPRECON - Tutoriales interactivos
 */

import { useCallback } from 'react'
import { driver, DriveStep, Config } from 'driver.js'
import { logger } from '@/utils/logger'
import 'driver.js/dist/driver.css'

export interface TutorialStep extends DriveStep {
  element: string
  popover: {
    title: string
    description: string
    side?: 'top' | 'right' | 'bottom' | 'left'
    align?: 'start' | 'center' | 'end'
  }
}

export interface TutorialConfig {
  steps: TutorialStep[]
  tutorialId: string
  showProgress?: boolean
  allowClose?: boolean
  overlayClickNext?: boolean
}

const TUTORIAL_STORAGE_KEY = 'gesprecon_tutorials_completed'

export const useTutorial = () => {
  /**
   * Verificar si un tutorial ya fue completado
   */
  const isTutorialCompleted = useCallback((tutorialId: string): boolean => {
    try {
      const completed = localStorage.getItem(TUTORIAL_STORAGE_KEY)
      if (!completed) return false
      const completedList = JSON.parse(completed) as string[]
      return completedList.includes(tutorialId)
    } catch {
      return false
    }
  }, [])

  /**
   * Marcar tutorial como completado
   */
  const markTutorialCompleted = useCallback((tutorialId: string) => {
    try {
      const completed = localStorage.getItem(TUTORIAL_STORAGE_KEY)
      const completedList = completed ? JSON.parse(completed) as string[] : []
      
      if (!completedList.includes(tutorialId)) {
        completedList.push(tutorialId)
        localStorage.setItem(TUTORIAL_STORAGE_KEY, JSON.stringify(completedList))
      }
    } catch (error) {
      logger.error('Error guardando tutorial completado:', error)
    }
  }, [])

  /**
   * Resetear un tutorial específico
   */
  const resetTutorial = useCallback((tutorialId: string) => {
    try {
      const completed = localStorage.getItem(TUTORIAL_STORAGE_KEY)
      if (!completed) return
      
      const completedList = JSON.parse(completed) as string[]
      const filtered = completedList.filter(id => id !== tutorialId)
      localStorage.setItem(TUTORIAL_STORAGE_KEY, JSON.stringify(filtered))
    } catch (error) {
      logger.error('Error reseteando tutorial:', error)
    }
  }, [])

  /**
   * Resetear todos los tutoriales
   */
  const resetAllTutorials = useCallback(() => {
    try {
      localStorage.removeItem(TUTORIAL_STORAGE_KEY)
    } catch (error) {
      logger.error('Error reseteando tutoriales:', error)
    }
  }, [])

  /**
   * Iniciar un tutorial
   */
  const startTutorial = useCallback((config: TutorialConfig, force: boolean = false) => {
    // Si ya fue completado y no es forzado, no iniciar
    if (!force && isTutorialCompleted(config.tutorialId)) {
      return
    }

    const driverConfig: Config = {
      showProgress: config.showProgress ?? true,
      allowClose: config.allowClose ?? true,
      overlayClickNext: config.overlayClickNext ?? false,
      steps: config.steps,
      
      // Configuración de textos en español
      nextBtnText: 'Siguiente →',
      prevBtnText: '← Anterior',
      doneBtnText: '✓ Finalizar',
      
      // Callbacks
      onDestroyed: () => {
        if (!force) {
          markTutorialCompleted(config.tutorialId)
        }
      },
      
      // Estilos personalizados
      popoverClass: 'gesprecon-tutorial-popover',
      progressText: '{{current}} de {{total}}'
    }

    const driverObj = driver(driverConfig)
    driverObj.drive()
  }, [isTutorialCompleted, markTutorialCompleted])

  return {
    startTutorial,
    isTutorialCompleted,
    markTutorialCompleted,
    resetTutorial,
    resetAllTutorials
  }
}
