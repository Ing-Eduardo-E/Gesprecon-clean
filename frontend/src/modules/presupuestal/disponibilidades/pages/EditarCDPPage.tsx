import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { X, AlertTriangle, Loader2 } from 'lucide-react'

import { EstadoCDP } from '../types/cdp.types'
import type { DisponibilidadPresupuestal, CDPFormData } from '../types/cdp.types'
import { useObtenerCDP, useActualizarCDP } from '../hooks/useCDP'
import CDPFormShadcn from '../components/CDPFormShadcn'
import { cn } from '@/lib/utils'
import { formatISODate } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

interface EditarCDPPageProps {
  onCerrar?: () => void
  cdpId?: number // Props alternativa si no se usa routing con useParams
}

const EditarCDPPage: React.FC<EditarCDPPageProps> = ({ onCerrar, cdpId }) => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  // Usar cdpId de props si está disponible, si no usar id de URL
  const cdpIdFinal = cdpId || (id ? parseInt(id) : null)

  const [error, setError] = useState<string | null>(null)
  const [puedeEditar, setPuedeEditar] = useState(false)

  // Hooks de React Query
  const { data: cdp, isLoading: loading, error: queryError } = useObtenerCDP(cdpIdFinal!, !!cdpIdFinal)
  const actualizarCDPMutation = useActualizarCDP()

  // Procesar el CDP cuando se carga
  useEffect(() => {
    if (cdp) {
      // Verificar si se puede editar (solo CDPs en estado ELABORADO y sin RP relacionados)
      const editable = cdp.estado === EstadoCDP.ELABORADO && !cdp.tiene_rps_relacionados
      setPuedeEditar(editable)

      if (!editable) {
        if (cdp.estado !== EstadoCDP.ELABORADO) {
          setError(`No se puede editar un CDP en estado ${cdp.estado}. Solo se pueden editar CDPs en estado ELABORADO.`)
        } else if (cdp.tiene_rps_relacionados) {
          setError('No se puede editar este CDP porque ya tiene Registros Presupuestales (RP) relacionados.')
        }
      } else {
        setError(null) // Limpiar errores anteriores si ahora es editable
      }
    }
  }, [cdp])

  // Manejar errores de la query
  useEffect(() => {
    if (queryError) {
      setError(queryError instanceof Error ? queryError.message : 'Error al cargar los datos del CDP')
    }
  }, [queryError])

  // Validar CDP ID
  useEffect(() => {
    if (!cdpIdFinal) {
      setError('ID de CDP no proporcionado')
    }
  }, [cdpIdFinal])

  const handleCerrar = () => {
    if (onCerrar) {
      onCerrar()
    } else {
      navigate('/dashboard/presupuestal/disponibilidades')
    }
  }

  const transformarCDPAFormData = (cdp: DisponibilidadPresupuestal): Partial<CDPFormData> => {
    return {
      numero_cdp: cdp.numero_cdp,
      vigencia_fiscal: cdp.vigencia_fiscal || 0, // Usar vigencia del CDP, no del sistema
      rubro_presupuestal: cdp.rubro_presupuestal,
      valor_solicitado: cdp.valor_solicitado,
      tipo_operacion: cdp.tipo_operacion,
      objeto_gasto: cdp.objeto_gasto,
      requiere_vigencias_futuras: cdp.requiere_vigencias_futuras,
      vigencias_futuras: cdp.vigencias_futuras,
      elaborado_por: cdp.elaborado_por,
      elaborado_por_id: String(cdp.elaborado_por_id || ''),
      responsable_presupuesto: cdp.responsable_presupuesto,
      responsable_presupuesto_id: String(cdp.responsable_presupuesto_id || ''),
      cargo_responsable: cdp.cargo_responsable,
      observaciones: cdp.observaciones,
      dependencia_solicitante: cdp.dependencia_solicitante,
      fecha_elaboracion: cdp.fecha_elaboracion || undefined,
      fecha_expedicion: cdp.fecha_expedicion || undefined,
      dias_vigencia_cdp: cdp.dias_vigencia_cdp,
      situacion_fondos: cdp.situacion_fondos,
      // Soporte multirrubro - mapear detalles correctamente
      detalles: cdp.detalles?.map(detalle => ({
        rubro_id: detalle.rubro?.id || detalle.rubro_presupuestal, // El backend devuelve un objeto 'rubro' con el ID
        valor: detalle.valor,
        tipo_operacion: cdp.tipo_operacion, // Usar el tipo de operación del CDP padre
        fuente_financiacion: detalle.fuente_financiacion,
        centro_costos: detalle.centro_costos
      })) || []
    }
  }

  const handleSubmit = async (formData: CDPFormData) => {
    if (!cdp) {
      toast.error('No se ha cargado la información del CDP')
      return
    }

    if (!puedeEditar) {
      const mensaje = cdp.estado !== EstadoCDP.ELABORADO
        ? `No se puede editar un CDP en estado ${cdp.estado}`
        : 'Este CDP tiene Registros Presupuestales relacionados y no puede editarse'
      toast.error(mensaje)
      return
    }

    try {
      setError(null)

      await actualizarCDPMutation.mutateAsync({
        id: cdp.id!,
        data: formData
      })

      // El toast success se maneja en el hook
      handleCerrar()

    } catch (error) {
      logger.error('Error actualizando CDP:', error)
      const errorMessage = error instanceof Error ? error.message : 'Error al actualizar el CDP'
      setError(errorMessage)
      toast.error(errorMessage)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
                [SYSTEM:PRESUPUESTAL:CDP:EDITAR]
              </span>
              <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
                EDITAR CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL
              </h1>
              <p className="pres-description text-pres-text-secondary transition-colors">
                Cargando información del CDP...
              </p>
            </div>
            {onCerrar && (
              <Button
                variant="outline"
                size="sm"
                onClick={handleCerrar}
                className={cn(
                  'h-9 w-9 p-0 flex-shrink-0 transition-all',
                  'hover:bg-red-50 dark:hover:bg-red-900/20',
                  'hover:border-red-300 dark:hover:border-red-700'
                )}
                title="Cerrar vista"
              >
                <X className="h-4 w-4 text-pres-text-secondary" />
              </Button>
            )}
          </div>

          <Card className="bg-pres-bg-card border-pres-border transition-colors">
            <CardContent className="py-8">
              <div className="flex items-center justify-center space-x-2">
                <Loader2 className="h-4 w-4 animate-spin text-pres-text-secondary" />
                <span className="text-sm text-pres-text-secondary">Cargando datos del CDP...</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  if (error || !cdp) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
                [SYSTEM:PRESUPUESTAL:CDP:EDITAR]
              </span>
              <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
                EDITAR CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL
              </h1>
              <p className="pres-description text-pres-text-secondary transition-colors">
                Error al cargar el CDP
              </p>
            </div>
            {onCerrar && (
              <Button
                variant="outline"
                size="sm"
                onClick={handleCerrar}
                className={cn(
                  'h-9 w-9 p-0 flex-shrink-0 transition-all',
                  'hover:bg-red-50 dark:hover:bg-red-900/20',
                  'hover:border-red-300 dark:hover:border-red-700'
                )}
                title="Cerrar vista"
              >
                <X className="h-4 w-4 text-pres-text-secondary" />
              </Button>
            )}
          </div>

          <Card className="bg-pres-bg-card border-pres-border transition-colors">
            <CardContent className="py-6">
              <div className="text-center space-y-3">
                <AlertTriangle className="h-12 w-12 text-red-500 dark:text-red-400 mx-auto" />
                <div>
                  <h3 className="text-lg font-semibold text-red-700 dark:text-red-400 transition-colors">Error al cargar CDP</h3>
                  <p className="text-sm text-red-600 dark:text-red-300 mt-2 transition-colors">
                    {error || 'CDP no encontrado'}
                  </p>
                </div>
                <Button
                  onClick={handleCerrar}
                  variant="outline"
                  className="mt-4"
                >
                  Volver a la lista
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  if (!puedeEditar) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
                [SYSTEM:PRESUPUESTAL:CDP:EDITAR]
              </span>
              <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
                EDITAR CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL
              </h1>
              <p className="pres-description text-pres-text-secondary transition-colors">
                CDP {cdp.numero_cdp}
              </p>
            </div>
            {onCerrar && (
              <Button
                variant="outline"
                size="sm"
                onClick={handleCerrar}
                className={cn(
                  'h-9 w-9 p-0 flex-shrink-0 transition-all',
                  'hover:bg-red-50 dark:hover:bg-red-900/20',
                  'hover:border-red-300 dark:hover:border-red-700'
                )}
                title="Cerrar vista"
              >
                <X className="h-4 w-4 text-pres-text-secondary" />
              </Button>
            )}
          </div>

          <div className="max-w-md mx-auto">
            <Card className="border-orange-200 dark:border-orange-800/50 bg-orange-50 dark:bg-orange-950/20 transition-colors">
              <CardContent className="pt-6">
                <div className="text-center space-y-4">
                  <div className="w-12 h-12 mx-auto bg-orange-100 dark:bg-orange-900/30 rounded-full flex items-center justify-center transition-colors">
                    <AlertTriangle className="h-6 w-6 text-orange-600 dark:text-orange-400" />
                  </div>

                  <div>
                    <h3 className="text-lg font-semibold text-orange-900 dark:text-orange-300 transition-colors">CDP no editable</h3>
                    <p className="text-sm text-orange-700 dark:text-orange-400 mt-1 transition-colors">
                      {cdp.estado === EstadoCDP.CERTIFICADO
                        ? `Este CDP está en estado ${cdp.estado} y ya no puede modificarse`
                        : `No se puede editar un CDP en estado ${cdp.estado}`
                      }
                    </p>
                  </div>

                  <div className="bg-pres-bg-card rounded-lg p-4 text-left border border-orange-200 dark:border-orange-800/50 transition-colors">
                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div>
                        <span className="text-pres-text-secondary">Número:</span>
                        <p className="font-medium text-pres-text">{cdp.numero_cdp}</p>
                      </div>
                      <div>
                        <span className="text-pres-text-secondary">Estado:</span>
                        <p className="font-medium text-orange-700 dark:text-orange-400">{cdp.estado}</p>
                      </div>
                      <div>
                        <span className="text-pres-text-secondary">Valor:</span>
                        <p className="font-medium text-pres-text">${cdp.valor_solicitado?.toLocaleString()}</p>
                      </div>
                      <div>
                        <span className="text-pres-text-secondary">Elaborado:</span>
                        <p className="font-medium text-pres-text">
                          {cdp.fecha_elaboracion ? formatISODate(cdp.fecha_elaboracion) : 'N/A'}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="flex gap-2 justify-center pt-2">
                    <Button
                      onClick={handleCerrar}
                      variant="default"
                      size="sm"
                    >
                      Volver a la lista
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-pres-bg transition-colors">
      <div className="space-y-4 p-6">
        {/* Header con botón de cierre */}
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
              [SYSTEM:PRESUPUESTAL:CDP:EDITAR]
            </span>
            <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
              EDITAR CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL
            </h1>
            <p className="pres-description text-pres-text-secondary transition-colors">
              Modificar CDP {cdp.numero_cdp} - Estado: {cdp.estado}
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={handleCerrar}
            className={cn(
              'h-9 w-9 p-0 flex-shrink-0 transition-all',
              'hover:bg-red-50 dark:hover:bg-red-900/20',
              'hover:border-red-300 dark:hover:border-red-700'
            )}
            title="Cerrar vista de edición"
          >
            <X className="h-4 w-4 text-pres-text-secondary" />
          </Button>
        </div>

        {/* Información de contexto */}
        <Card className="bg-blue-50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-800/50 transition-colors">
          <CardHeader className="pb-2 pt-3">
            <CardTitle className="text-sm text-blue-800 dark:text-blue-300 transition-colors">Editando CDP existente</CardTitle>
          </CardHeader>
          <CardContent className="pt-0 pb-3">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div>
                <span className="font-medium text-blue-700 dark:text-blue-400">Número:</span>
                <span className="ml-1 text-blue-600 dark:text-blue-300">{cdp.numero_cdp}</span>
              </div>
              <div>
                <span className="font-medium text-blue-700 dark:text-blue-400">Fecha elaboración:</span>
                <span className="ml-1 text-blue-600 dark:text-blue-300">
                  {cdp.fecha_elaboracion ? formatISODate(cdp.fecha_elaboracion) : 'N/A'}
                </span>
              </div>
              <div>
                <span className="font-medium text-blue-700 dark:text-blue-400">Estado actual:</span>
                <span className="ml-1 text-blue-600 dark:text-blue-300">{cdp.estado}</span>
              </div>
            </div>
            <p className="text-xs text-blue-600 dark:text-blue-400 mt-2 transition-colors">
              💡 Recuerde que solo se pueden editar CDPs en estado ELABORADO que no tengan RP relacionados
            </p>
          </CardContent>
        </Card>

        {/* Formulario de edición */}
        <div className="bg-pres-bg-card rounded-lg border border-pres-border shadow-sm overflow-hidden transition-colors">
          <CDPFormShadcn
            onSubmit={handleSubmit}
            onCancel={handleCerrar}
            rubros={[]} // No usado, rubros se cargan internamente
            loading={actualizarCDPMutation.isPending}
            initialData={transformarCDPAFormData(cdp)}
          />
        </div>
      </div>
    </div>
  )
}

export default EditarCDPPage