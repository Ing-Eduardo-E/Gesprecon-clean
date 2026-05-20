import React, { createContext, useContext, useState, useCallback, useEffect } from 'react'
import { X, CheckCircle, AlertCircle, AlertTriangle, Info } from 'lucide-react'
import { cn } from '@/lib/utils'

interface Toast {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  title: string
  message?: string
  duration?: number
  persistent?: boolean
  action?: {
    label: string
    onClick: () => void
  }
}

interface ToastContextType {
  toasts: Toast[]
  addToast: (toast: Omit<Toast, 'id'>) => string
  removeToast: (id: string) => void
  clearAllToasts: () => void
}

const ToastContext = createContext<ToastContextType | undefined>(undefined)

/**
 * Hook para usar el sistema de notificaciones toast
 */
export const useToast = () => {
  const context = useContext(ToastContext)
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider')
  }
  return context
}

/**
 * Proveedor del contexto de notificaciones toast
 */
export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<Toast[]>([])

  const addToast = useCallback((toast: Omit<Toast, 'id'>) => {
    const id = Date.now().toString()
    const newToast = { ...toast, id }
    
    setToasts(prev => [...prev, newToast])
    
    // Auto-eliminar si no es persistente
    if (!toast.persistent && toast.duration !== 0) {
      const duration = toast.duration || 5000
      setTimeout(() => {
        removeToast(id)
      }, duration)
    }
    
    return id
  }, [])

  const removeToast = useCallback((id: string) => {
    setToasts(prev => prev.filter(toast => toast.id !== id))
  }, [])

  const clearAllToasts = useCallback(() => {
    setToasts([])
  }, [])

  return (
    <ToastContext.Provider value={{ toasts, addToast, removeToast, clearAllToasts }}>
      {children}
      <ToastContainer />
    </ToastContext.Provider>
  )
}

/**
 * Componente contenedor de notificaciones toast
 */
const ToastContainer: React.FC = () => {
  const { toasts, removeToast } = useToast()

  return (
    <div className="fixed top-4 right-4 z-50 space-y-2 max-w-sm w-full">
      {toasts.map(toast => (
        <ToastItem key={toast.id} toast={toast} onRemove={removeToast} />
      ))}
    </div>
  )
}

/**
 * Componente individual de notificación toast
 */
const ToastItem: React.FC<{ toast: Toast; onRemove: (id: string) => void }> = ({
  toast,
  onRemove
}) => {
  const [isVisible, setIsVisible] = useState(false)

  useEffect(() => {
    // Animación de entrada
    const timer = setTimeout(() => setIsVisible(true), 10)
    return () => clearTimeout(timer)
  }, [])

  const handleRemove = useCallback(() => {
    setIsVisible(false)
    setTimeout(() => onRemove(toast.id), 300)
  }, [toast.id, onRemove])

  const icons = {
    success: <CheckCircle className="h-5 w-5 text-green-500" />,
    error: <AlertCircle className="h-5 w-5 text-red-500" />,
    warning: <AlertTriangle className="h-5 w-5 text-yellow-500" />,
    info: <Info className="h-5 w-5 text-nomin-accent-copper" />
  }

  const bgColors = {
    success: 'bg-green-50 border-green-200',
    error: 'bg-red-50 border-red-200',
    warning: 'bg-yellow-50 border-yellow-200',
    info: 'bg-nomin-accent-copper/10 border-nomin-accent-copper/30'
  }

  return (
    <div
      className={cn(
        'relative flex items-start space-x-3 p-4 rounded-lg border shadow-lg transition-all duration-300 transform',
        bgColors[toast.type],
        isVisible ? 'translate-x-0 opacity-100' : 'translate-x-full opacity-0'
      )}
    >
      <div className="flex-shrink-0">
        {icons[toast.type]}
      </div>
      
      <div className="flex-1 min-w-0">
        <h4 className="text-sm font-semibold text-gray-900">{toast.title}</h4>
        {toast.message && (
          <p className="text-sm text-gray-600 mt-1">{toast.message}</p>
        )}
        {toast.action && (
          <button
            onClick={toast.action.onClick}
            className="mt-2 text-sm font-medium text-nomin-accent-copper hover:text-blue-800 underline"
          >
            {toast.action.label}
          </button>
        )}
      </div>
      
      <div className="flex-shrink-0 ml-4">
        <button
          onClick={handleRemove}
          className="inline-flex text-gray-400 hover:text-gray-600 focus:outline-none"
          aria-label="Cerrar notificación"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}

/**
 * Componentes de conveniencia para diferentes tipos de notificaciones
 */
export const useToastHelpers = () => {
  const { addToast } = useToast()

  const success = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title' | 'message'>>) => {
    return addToast({ type: 'success', title, message, ...options })
  }, [addToast])

  const error = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title' | 'message'>>) => {
    return addToast({ type: 'error', title, message, ...options })
  }, [addToast])

  const warning = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title' | 'message'>>) => {
    return addToast({ type: 'warning', title, message, ...options })
  }, [addToast])

  const info = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title' | 'message'>>) => {
    return addToast({ type: 'info', title, message, ...options })
  }, [addToast])

  return { success, error, warning, info }
}

/**
 * Componente para mostrar notificaciones de operaciones asíncronas
 */
export const AsyncOperationToast: React.FC<{
  operation: () => Promise<unknown>
  successMessage: string
  errorMessage: string
  loadingMessage?: string
  onSuccess?: () => void
  onError?: (error: Error) => void
}> = ({
  operation,
  successMessage,
  errorMessage,
  loadingMessage = 'Procesando...',
  onSuccess,
  onError
}) => {
  const { addToast, removeToast } = useToast()

  const handleOperation = useCallback(async () => {
    const loadingId = addToast({
      type: 'info',
      title: loadingMessage,
      persistent: true
    })

    try {
      await operation()
      
      // Eliminar notificación de carga
      removeToast(loadingId)
      
      // Mostrar notificación de éxito
      addToast({
        type: 'success',
        title: successMessage
      })
      
      onSuccess?.()
    } catch (error) {
      // Eliminar notificación de carga
      removeToast(loadingId)
      
      // Mostrar notificación de error
      addToast({
        type: 'error',
        title: errorMessage,
        message: error instanceof Error ? error.message : 'Error desconocido'
      })
      
      if (error instanceof Error) {
        onError?.(error)
      }
    }
  }, [operation, successMessage, errorMessage, loadingMessage, addToast, removeToast, onSuccess, onError])

  return (
    <button
      onClick={handleOperation}
      className="inline-flex items-center justify-center rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 bg-primary text-primary-foreground hover:bg-primary/90 h-10 px-4 py-2"
    >
      Ejecutar Operación
    </button>
  )
}