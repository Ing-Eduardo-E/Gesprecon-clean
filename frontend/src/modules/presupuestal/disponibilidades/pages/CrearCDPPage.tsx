import React from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { X } from 'lucide-react'
import CDPFormShadcn from '../components/CDPFormShadcn'
import type { CDPFormData } from '../types/cdp.types'
import { useCrearCDP } from '../hooks/useCDP'
import { 
  analizarErrorPresupuestal, 
  formatearMensajeError 
} from '@/modules/presupuestal/shared/utils/presupuestoErrorHandler'
import { getModuleColors } from '@/lib/module-colors'
import { cn } from '@/lib/utils'
import { logger } from '@/utils/logger'

interface CrearCDPPageProps {
  onCerrar?: () => void
}

// Error Boundary simple para capturar errores
class CDPErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    logger.error('❌ Error en CDP Form:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="p-6 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg transition-colors">
          <h2 className="pres-title text-lg text-red-900 dark:text-red-300 mb-2 transition-colors">Error al cargar el formulario</h2>
          <p className="text-sm text-red-700 dark:text-red-300 mb-4 transition-colors">{this.state.error?.message}</p>
          <pre className="text-xs bg-pres-bg-inset text-pres-text p-3 rounded border border-pres-border overflow-auto max-h-48 transition-colors">
            {this.state.error?.stack}
          </pre>
          <Button
            onClick={() => this.setState({ hasError: false, error: null })}
            className="mt-4 bg-red-600 hover:bg-red-700 text-white shadow-lg shadow-red-900/30 dark:shadow-red-500/20 transition-all"
          >
            Reintentar
          </Button>
        </div>
      )
    }

    return this.props.children
  }
}

const CrearCDPPage: React.FC<CrearCDPPageProps> = ({ onCerrar }) => {
  const navigate = useNavigate()
  const crearCDPMutation = useCrearCDP()

  // Colores del módulo presupuestal
  const moduleColors = getModuleColors('presupuestal')

  const handleSubmit = async (data: CDPFormData) => {
    try {
      logger.debug('🚀 [CrearCDPPage] Iniciando creación de CDP con datos:', data)
      
      const result = await crearCDPMutation.mutateAsync(data)

      logger.debug('✅ [CrearCDPPage] CDP creado exitosamente:', result)

      // Mostrar mensaje de éxito inmediato
      toast.success(`CDP ${result?.numero_cdp || 'nuevo'} creado exitosamente!`, {
        duration: 3000
      })

      // Si hay callback onCerrar (desde CDPManager), usarlo
      // Si no, navegar (desde ruta directa)
      if (onCerrar) {
        onCerrar()
      } else {
        navigate('/presupuestal/cdp', { replace: true })
      }

    } catch (error: unknown) {
      logger.debug('🔍 [CrearCDPPage] Entrando al bloque catch')
      logger.error('❌ [CrearCDPPage] Error completo:', error)
      logger.debug('🔍 [CrearCDPPage] Tipo de error:', typeof error)
      logger.debug('🔍 [CrearCDPPage] Error.response:', axios.isAxiosError(error) ? error.response : undefined)
      
      // Analizar el error usando la utilidad presupuestal
      logger.debug('🔍 [CrearCDPPage] Llamando a analizarErrorPresupuestal...')
      const errorInfo = analizarErrorPresupuestal(error)
      logger.debug('🔍 [CrearCDPPage] errorInfo recibido:', errorInfo)
      
      const mensajeFormateado = formatearMensajeError(errorInfo)
      logger.debug('🔍 [CrearCDPPage] mensajeFormateado:', mensajeFormateado)
      
      logger.error('❌ [CrearCDPPage] Error analizado:', errorInfo)
      
      // Mostrar mensaje de error apropiado
      logger.debug('🔍 [CrearCDPPage] Mostrando toast con título:', mensajeFormateado.titulo)
      toast.error(mensajeFormateado.titulo, {
        duration: errorInfo.tipo === 'PRESUPUESTO_NO_APROBADO' ? 10000 : 6000, // Más tiempo para errores críticos
        description: mensajeFormateado.descripcion 
          ? `${mensajeFormateado.mensaje}\n\n${mensajeFormateado.descripcion}` 
          : mensajeFormateado.mensaje,
        action: errorInfo.tipo === 'PRESUPUESTO_NO_APROBADO' ? {
          label: 'Ver guía',
          onClick: () => {
            // Mostrar información adicional
            toast.info('Aprobación de Presupuesto', {
              duration: 15000,
              description: 'Para aprobar el presupuesto:\n1. Vaya al menú Presupuestal\n2. Seleccione "Rubros Presupuestales"\n3. Haga clic en el botón "Aprobar Presupuesto"\n4. Seleccione GASTOS y la vigencia correspondiente\n5. Confirme la aprobación'
            })
          }
        } : undefined
      })
    }
  }

  const handleCancel = () => {
    if (onCerrar) {
      onCerrar()
    } else {
      navigate('/presupuestal/cdp')
    }
  }

  return (
    <CDPErrorBoundary>
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          {/* Header con botón de cierre */}
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
                [SYSTEM:PRESUPUESTAL:CDP:CREAR]
              </span>
              <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
                CREAR CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL
              </h1>
              <p className="pres-description text-pres-text-secondary transition-colors">
                Complete el formulario para crear un nuevo CDP
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleCancel}
              className={cn(
                'h-9 w-9 p-0 flex-shrink-0 transition-all',
                'hover:bg-red-50 dark:hover:bg-red-900/20',
                'hover:border-red-300 dark:hover:border-red-700'
              )}
              title="Cerrar formulario"
            >
              <X className="h-4 w-4 text-pres-text-secondary" />
            </Button>
          </div>
          
          {/* Contenido del formulario embebido */}
          <div className="bg-pres-bg-card rounded-lg border border-pres-border shadow-sm overflow-hidden transition-colors">
            <CDPFormShadcn
              onSubmit={handleSubmit}
              onCancel={handleCancel}
              rubros={[]} // Los rubros ahora se cargan en el componente interno
              loading={crearCDPMutation.isPending}
            />
          </div>
        </div>
      </div>
    </CDPErrorBoundary>
  )
}

export default CrearCDPPage
