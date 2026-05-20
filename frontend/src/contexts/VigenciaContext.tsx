/**
 * Context: VigenciaContext
 * Sistema GESPRECON - Frontend
 *
 * Context global para gestión de vigencias fiscales
 * Permite a toda la aplicación acceder a la vigencia actual y cambiar entre vigencias
 */

import React, { useState, useEffect, useCallback } from 'react'
import type {
  Vigencia,
  VigenciaContextType,
  VigenciaProviderProps,
  CrearVigenciaFuturaDTO,
  CrearVigenciaHistoricaDTO,
  CerrarVigenciaDTO
} from '../modules/vigencias/types/vigencia.types'
import { vigenciaService, VigenciaAuthError } from '../modules/vigencias/services/vigenciaService'
import { useAuth } from '../modules/autenticacion/hooks/useAuth'
import { authService } from '../modules/autenticacion/services/authService'
import { VigenciaContext } from './VigenciaContextDefinition'
import { logger } from '@/utils/logger'

// ============================================================================
// PROVIDER
// ============================================================================

export const VigenciaProvider: React.FC<VigenciaProviderProps> = ({ children }) => {
  const { user } = useAuth()

  const [vigenciaActual, setVigenciaActual] = useState<Vigencia | null>(null)
  const [vigencias, setVigencias] = useState<Vigencia[]>([])
  const [modoConsulta, setModoConsulta] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)

  /**
   * Cargar vigencias de la empresa
   * NOTA: Solo depende de 'user' para evitar dependencias circulares
   * IMPORTANTE: SUPERADMIN no necesita vigencias (usuario global del sistema)
   */
  const cargarVigencias = useCallback(async () => {
    // SUPERADMIN no necesita vigencias - es un usuario global
    if (user?.rol?.codigo === 'SUPERADMIN') {
      if (import.meta.env.DEV) {
        // eslint-disable-next-line no-console
        logger.debug('ℹ️ [VigenciaContext] Usuario SUPERADMIN detectado - No aplica sistema de vigencias')
      }
      setLoading(false)
      setVigencias([])
      setVigenciaActual(null)
      setModoConsulta(false)
      return
    }

    // Obtener empresaId directamente del usuario
    const empresaId = user?.empresa?.id || null

    if (!empresaId) {
      logger.warn('⚠️ [VigenciaContext] No hay empresa_id, no se pueden cargar vigencias')
      setLoading(false)
      return
    }

    // Validar sesión antes de hacer fetch.
    // NOTA: getToken() siempre retorna null (HttpOnly cookies).
    // isTokenValid() comprueba si hay datos de usuario en storage — indicador correcto.
    if (!authService.isTokenValid()) {
      logger.warn('⚠️ [VigenciaContext] No hay sesión activa, no se pueden cargar vigencias')
      setLoading(false)
      return
    }

    try {
      setLoading(true)
      setError(null)

      const vigenciasData = await vigenciaService.listarPorEmpresa(empresaId, {
        incluir_cerradas: true,
        incluir_futuras: true
      })

      setVigencias(vigenciasData)

      // =========================================================================
      // LÓGICA DE AUTO-SELECCIÓN DE VIGENCIA
      // =========================================================================
      // - Si hay UNA sola vigencia disponible → Auto-seleccionarla
      // - Si hay MÚLTIPLES vigencias → NO auto-seleccionar, el modal permitirá elegir
      // =========================================================================

      // Filtrar vigencias que el usuario puede usar (ABIERTA o FUTURA, no CERRADA para edición)
      const vigenciasDisponibles = vigenciasData.filter(v =>
        v.estado === 'ABIERTA' || v.estado === 'FUTURA'
      )

      const storedVigenciaId = localStorage.getItem('vigenciaActivaId')
      let vigenciaRestaurada = false

      if (storedVigenciaId) {
        // Intentar restaurar la selección previa
        const vigenciaGuardada = vigenciasData.find(v => v.id.toString() === storedVigenciaId)
        if (vigenciaGuardada) {
          logger.debug('ℹ️ [VigenciaContext] Restaurando vigencia desde storage:', vigenciaGuardada.anio)
          setVigenciaActual(vigenciaGuardada)
          setModoConsulta(!vigenciaGuardada.es_actual)
          vigenciaRestaurada = true
        } else {
          // Si el ID guardado ya no es válido, limpiar
          localStorage.removeItem('vigenciaActivaId')
          localStorage.removeItem('vigenciaActivaAnio')
        }
      }

      if (!vigenciaRestaurada) {
        if (vigenciasDisponibles.length === 1) {
          // Solo hay una opción, auto-seleccionarla
          logger.debug('ℹ️ [VigenciaContext] Una sola vigencia disponible, auto-seleccionando:', vigenciasDisponibles[0].anio)
          setVigenciaActual(vigenciasDisponibles[0])
          setModoConsulta(false)
        } else if (vigenciasDisponibles.length > 1) {
          // Múltiples vigencias disponibles, NO auto-seleccionar
          // El VigenciaInterceptor mostrará el modal de selección
          if (import.meta.env.DEV) {
            // eslint-disable-next-line no-console
            logger.debug('ℹ️ [VigenciaContext] Múltiples vigencias disponibles, requiere selección del usuario:',
              vigenciasDisponibles.map(v => v.anio))
          }
          setVigenciaActual(null)
        } else {
          // No hay vigencias disponibles (solo cerradas o ninguna)
          const vigenciaAbierta = vigenciasData.find(v => v.es_actual)
          if (vigenciaAbierta) {
            setVigenciaActual(vigenciaAbierta)
            setModoConsulta(false)
          } else {
            logger.error('❌ [VigenciaContext] NO SE ENCONTRÓ VIGENCIA DISPONIBLE')
            logger.error('[VigenciaContext] Vigencias en BD:', vigenciasData.map(v => ({
              id: v.id,
              anio: v.anio,
              estado: v.estado,
              es_actual: v.es_actual
            })))
          }
        }
      }

    } catch (err) {
      logger.error('❌ [VigenciaContext] Error al cargar vigencias:', err)

      // Si es error de autenticación, notificar al sistema
      if (err instanceof VigenciaAuthError) {
        logger.error('🔐 [VigenciaContext] Error de autenticación detectado')
        window.dispatchEvent(new CustomEvent('auth-session-expired'))
        setError(new Error('Su sesión ha expirado. Por favor, inicie sesión nuevamente.'))
      } else {
        setError(err instanceof Error ? err : new Error('Error al cargar vigencias'))
      }
    } finally {
      setLoading(false)
    }
  }, [user])

  /**
   * Efecto inicial: cargar vigencias al montar
   * Solo se ejecuta cuando el usuario cambia (login/logout)
   * NOTA: No incluimos cargarVigencias en dependencias para evitar loops infinitos
   */
  useEffect(() => {
    // Validar que el usuario esté disponible antes de cargar vigencias
    if (!user) {
      setLoading(false)
      return
    }

    cargarVigencias()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user])

  /**
   * Escuchar eventos de autenticación para limpiar vigencias
   */
  useEffect(() => {
    const handleSessionExpired = () => {
      setVigenciaActual(null)
      setVigencias([])
      setModoConsulta(false)
      setError(new Error('Su sesión ha expirado. Por favor, inicie sesión nuevamente.'))
    }

    const handleAuthChange = () => {
      // Cuando el usuario hace logout normal, también limpiar vigencias.
      // isTokenValid() comprueba si hay usuario en storage (tras login = true, tras logout = false).
      // No usar getToken() — siempre retorna null con arquitectura HttpOnly cookies.
      if (!authService.isTokenValid()) {
        setVigenciaActual(null)
        setVigencias([])
        setModoConsulta(false)
        setError(null)
      }
    }

    window.addEventListener('auth-session-expired', handleSessionExpired)
    window.addEventListener('auth-change', handleAuthChange)

    return () => {
      window.removeEventListener('auth-session-expired', handleSessionExpired)
      window.removeEventListener('auth-change', handleAuthChange)
    }
  }, [])

  /**
   * Sincronizar vigencia actual con localStorage para acceso desde axios
   */
  useEffect(() => {
    if (vigenciaActual) {
      localStorage.setItem('vigenciaActivaId', vigenciaActual.id.toString())
      localStorage.setItem('vigenciaActivaAnio', vigenciaActual.anio.toString())
    } else {
      localStorage.removeItem('vigenciaActivaId')
      localStorage.removeItem('vigenciaActivaAnio')
    }
  }, [vigenciaActual])

  /**
   * Cambiar a una vigencia específica
   */
  const cambiarVigencia = useCallback((vigenciaId: number) => {
    const vigencia = vigencias.find(v => v.id === vigenciaId)
    if (vigencia) {
      setVigenciaActual(vigencia)
      setModoConsulta(!vigencia.es_actual)

      // Disparar evento global para notificar cambio de vigencia
      window.dispatchEvent(new CustomEvent('vigencia-changed', {
        detail: {
          vigenciaId: vigencia.id,
          anio: vigencia.anio,
          estado: vigencia.estado,
          es_actual: vigencia.es_actual
        }
      }))
    }
  }, [vigencias])

  /**
   * Volver a la vigencia actual (salir de modo consulta)
   */
  const volverVigenciaActual = useCallback(() => {
    const vigenciaAbierta = vigencias.find(v => v.es_actual)
    if (vigenciaAbierta) {
      setVigenciaActual(vigenciaAbierta)
      setModoConsulta(false)
    }
  }, [vigencias])

  /**
   * Recargar vigencias (útil después de crear/cerrar)
   */
  const recargarVigencias = useCallback(async () => {
    await cargarVigencias()
  }, [cargarVigencias])

  /**
   * Crear vigencia futura
   */
  const crearVigenciaFutura = useCallback(async (dto: CrearVigenciaFuturaDTO): Promise<Vigencia> => {
    const empresaId = user?.empresa?.id || null
    if (!empresaId) {
      throw new Error('No se pudo obtener el ID de la empresa')
    }

    const vigenciaCreada = await vigenciaService.crearVigenciaFutura({
      ...dto,
      empresa_id: empresaId
    })

    // Recargar vigencias para reflejar la nueva
    await recargarVigencias()

    return vigenciaCreada
  }, [user, recargarVigencias])

  /**
   * Crear vigencia histórica
   */
  const crearVigenciaHistorica = useCallback(async (dto: CrearVigenciaHistoricaDTO): Promise<Vigencia> => {
    const empresaId = user?.empresa?.id || null
    if (!empresaId) {
      throw new Error('No se pudo obtener el ID de la empresa')
    }

    const vigenciaCreada = await vigenciaService.crearVigenciaHistorica({
      ...dto,
      empresa_id: empresaId
    })

    // Recargar vigencias
    await recargarVigencias()

    return vigenciaCreada
  }, [user, recargarVigencias])

  /**
   * Cerrar vigencia
   */
  const cerrarVigencia = useCallback(async (vigenciaId: number, dto: CerrarVigenciaDTO): Promise<Vigencia> => {
    const vigenciaCerrada = await vigenciaService.cerrarVigencia(vigenciaId, dto)

    // Recargar vigencias
    await recargarVigencias()

    return vigenciaCerrada
  }, [recargarVigencias])

  /**
   * Activar vigencia futura
   */
  const activarVigencia = useCallback(async (vigenciaId: number): Promise<Vigencia> => {
    const vigenciaActivada = await vigenciaService.activarVigencia(vigenciaId)

    // Recargar vigencias
    await recargarVigencias()

    return vigenciaActivada
  }, [recargarVigencias])

  // Valor del contexto
  const value: VigenciaContextType = {
    vigenciaActual,
    vigencias,
    modoConsulta,
    loading,
    error,
    cambiarVigencia,
    volverVigenciaActual,
    recargarVigencias,
    crearVigenciaFutura,
    crearVigenciaHistorica,
    cerrarVigencia,
    activarVigencia
  }

  // PANTALLA DE CARGA: Mostrar mientras se carga la vigencia inicial
  // Esto asegura que TODOS los módulos tengan vigencia disponible desde el inicio
  // IMPORTANTE: No bloquear a SUPERADMIN (no necesita vigencias)
  // IMPORTANTE: No bloquear a usuarios en primer login (deben poder cambiar contraseña)
  if (loading && !vigenciaActual && !error && user?.rol?.codigo !== 'SUPERADMIN' && !user?.is_first_login) {
    return (
      <VigenciaContext.Provider value={value}>
        <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-gesprecon-primary/5 to-gesprecon-secondary/5">
          <div className="text-center space-y-4">
            <div className="relative">
              <div className="animate-spin rounded-full h-16 w-16 border-4 border-gesprecon-primary/20 border-t-gesprecon-primary mx-auto"></div>
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="h-8 w-8 rounded-full bg-gesprecon-primary/10"></div>
              </div>
            </div>
            <div className="space-y-2">
              <p className="text-lg font-semibold text-gesprecon-fog">Cargando Sistema</p>
              <p className="text-sm text-muted-foreground">Preparando vigencia fiscal...</p>
              <div className="flex items-center justify-center gap-1 mt-3">
                <div className="h-1.5 w-1.5 rounded-full bg-gesprecon-primary animate-bounce [animation-delay:-0.3s]"></div>
                <div className="h-1.5 w-1.5 rounded-full bg-gesprecon-primary animate-bounce [animation-delay:-0.15s]"></div>
                <div className="h-1.5 w-1.5 rounded-full bg-gesprecon-primary animate-bounce"></div>
              </div>
            </div>
          </div>
        </div>
      </VigenciaContext.Provider>
    )
  }

  // PANTALLA DE ERROR: Si hubo un error al cargar la vigencia
  // IMPORTANTE: No bloquear a usuarios en primer login (deben poder cambiar contraseña)
  if (error && !vigenciaActual && !user?.is_first_login) {
    return (
      <VigenciaContext.Provider value={value}>
        <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-red-50 to-orange-50 dark:from-red-950 dark:to-orange-950">
          <div className="text-center space-y-4 max-w-md px-6">
            <div className="mx-auto w-16 h-16 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
              <svg className="w-8 h-8 text-red-600 dark:text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <div className="space-y-2">
              <p className="text-lg font-semibold text-red-900 dark:text-red-200">Error al cargar vigencia</p>
              <p className="text-sm text-red-700 dark:text-red-300">{error.message}</p>
            </div>
            <button
              onClick={() => recargarVigencias()}
              className="px-4 py-2 bg-red-600 dark:bg-red-700 text-white rounded-md hover:bg-red-700 dark:hover:bg-red-800 transition-colors"
            >
              Reintentar
            </button>
          </div>
        </div>
      </VigenciaContext.Provider>
    )
  }

  // ADVERTENCIA: Si no hay vigencia pero tampoco está cargando ni hay error
  // Esto puede ocurrir si el usuario no tiene empresa asignada
  // IMPORTANTE: Solo mostrar si el usuario ESTÁ autenticado Y NO es SUPERADMIN
  // IMPORTANTE: No bloquear a usuarios en primer login — deben poder cambiar contraseña
  //             antes de preocuparse por la vigencia fiscal
  if (!vigenciaActual && !loading && !error && user && user.rol?.codigo !== 'SUPERADMIN' && !user?.is_first_login) {
    return (
      <VigenciaContext.Provider value={value}>
        <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-yellow-50 to-orange-50 dark:from-yellow-950 dark:to-orange-950">
          <div className="text-center space-y-4 max-w-md px-6">
            <div className="mx-auto w-16 h-16 rounded-full bg-yellow-100 dark:bg-yellow-900/30 flex items-center justify-center">
              <svg className="w-8 h-8 text-yellow-600 dark:text-yellow-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div className="space-y-2">
              <p className="text-lg font-semibold text-yellow-900 dark:text-yellow-200">No hay vigencia fiscal activa</p>
              <p className="text-sm text-yellow-700 dark:text-yellow-300">
                No se encontró una vigencia fiscal activa para su empresa.
                Por favor, contacte al administrador del sistema.
              </p>
            </div>
          </div>
        </div>
      </VigenciaContext.Provider>
    )
  }

  // Si no hay usuario autenticado, simplemente renderizar children sin bloquear
  // Esto permite que las rutas públicas funcionen correctamente
  if (!user) {
    return (
      <VigenciaContext.Provider value={value}>
        {children}
      </VigenciaContext.Provider>
    )
  }

  return (
    <VigenciaContext.Provider value={value}>
      {children}
    </VigenciaContext.Provider>
  )
}
