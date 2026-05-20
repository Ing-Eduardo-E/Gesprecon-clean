/**
 * Página de Detalle del CDP
 * Vista completa de un CDP con todas sus secciones y acciones contextuales
 */

import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { Loader2, AlertTriangle } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

import CDPDetalleHeader from '../components/CDPDetalleHeader'
import CDPDetalleContent from '../components/CDPDetalleContent'
import CDPDetalleHistorial from '../components/CDPDetalleHistorial'
import VistaPreviewCDP from '../components/VistaPreviewCDP'
import IniciarProcesoModal from '../components/IniciarProcesoModal'

import { useObtenerCDP, useCambiarEstadoCDP, useAnularCDP, useDuplicarCDP } from '../hooks/useCDP'
import { EstadoCDP } from '../types/cdp.types'
import { logger } from '@/utils/logger'

interface DetalleCDPPageProps {
    onCerrar?: () => void
    onEditar?: (id: number) => void
    cdpId?: number
}

const DetalleCDPPage: React.FC<DetalleCDPPageProps> = ({ onCerrar, onEditar, cdpId }) => {
    const { id } = useParams<{ id: string }>()
    const navigate = useNavigate()

    // Determinar ID del CDP
    const cdpIdFinal = cdpId || (id ? parseInt(id) : null)

    // Estados locales
    const [mostrarVistaImpresion, setMostrarVistaImpresion] = useState(false)
    const [mostrarModalProceso, setMostrarModalProceso] = useState(false)

    // Queries y Mutations
    const { data: cdp, isLoading, error } = useObtenerCDP(cdpIdFinal!, !!cdpIdFinal)
    const cambiarEstadoMutation = useCambiarEstadoCDP()
    const anularMutation = useAnularCDP()
    const duplicarMutation = useDuplicarCDP()

    // Handlers
    const handleCerrar = () => {
        if (onCerrar) {
            onCerrar()
        } else {
            navigate('/dashboard/presupuestal/disponibilidades')
        }
    }

    const handleEditar = () => {
        if (!cdp?.id) return

        // Si hay callback onEditar, usarlo (estamos en CDPManager)
        if (onEditar) {
            onEditar(cdp.id)
        } else {
            // Si no hay callback, navegar directamente (estamos en ruta independiente)
            navigate(`/dashboard/presupuestal/disponibilidades/editar/${cdp.id}`)
        }
    }

    const handleCertificar = async () => {
        if (!cdp?.id) return

        try {
            await cambiarEstadoMutation.mutateAsync({
                id: cdp.id,
                data: { estado: EstadoCDP.CERTIFICADO }
            })
            toast.success('CDP certificado exitosamente')

            // Volver a la vista anterior después de certificar
            handleCerrar()
        } catch (error) {
            logger.error('Error al certificar CDP:', error)
            const errorMessage = error instanceof Error ? error.message : 'Error al certificar el CDP'
            toast.error(errorMessage)
        }
    }

    const handleAnular = async () => {
        if (!cdp?.id) return

        // Solicitar motivo de anulación
        const motivo = window.prompt('Ingrese el motivo de anulación (mínimo 10 caracteres):')

        if (!motivo) {
            toast.info('Anulación cancelada')
            return
        }

        if (motivo.trim().length < 10) {
            toast.error('El motivo debe tener al menos 10 caracteres')
            return
        }

        try {
            await anularMutation.mutateAsync({ id: cdp.id, motivo: motivo.trim() })
            toast.success('CDP anulado exitosamente')
        } catch (error) {
            logger.error('Error al anular CDP:', error)
            toast.error('Error al anular el CDP')
        }
    }

    const handleDuplicar = async () => {
        if (!cdp?.id) return

        try {
            const resultado = await duplicarMutation.mutateAsync(cdp.id)
            toast.success(`CDP duplicado exitosamente: ${resultado.numero_cdp}`, {
                description: 'Ahora puede editar la fecha de expedición y otros campos'
            })

            // Navegar directamente al formulario de edición
            if (resultado.id) {
                if (onEditar) {
                    // Si estamos en CDPManager, usar el callback
                    onEditar(resultado.id)
                } else {
                    // Si no, navegar directamente
                    navigate(`/dashboard/presupuestal/disponibilidades/editar/${resultado.id}`)
                }
            }
        } catch (error) {
            logger.error('Error al duplicar CDP:', error)
            toast.error('Error al duplicar el CDP')
        }
    }

    const handleImprimir = () => {
        if (!cdp) return
        setMostrarVistaImpresion(true)
    }

    // Handler para iniciar proceso de contratación (SIA OBSERVA)
    const handleIniciarProceso = () => {
        if (!cdp) return
        setMostrarModalProceso(true)
    }

    // Loading state
    if (isLoading) {
        return (
            <div className="space-y-4 p-6">
                <div className="flex items-center justify-between pb-4 border-b border-pres-border transition-colors">
                    <div>
                        <h1 className="text-2xl font-bold text-pres-text transition-colors">Cargando CDP...</h1>
                        <p className="text-sm text-pres-text-secondary mt-1 transition-colors">Obteniendo información del certificado</p>
                    </div>
                    {onCerrar && (
                        <Button onClick={handleCerrar} variant="ghost" size="sm" className="text-pres-text hover:bg-pres-bg-inset transition-colors">
                            Cerrar
                        </Button>
                    )}
                </div>

                <Card className="border-pres-border bg-pres-bg-card transition-colors">
                    <CardContent className="py-12">
                        <div className="flex flex-col items-center justify-center space-y-4">
                            <Loader2 className="h-8 w-8 animate-spin text-blue-600 dark:text-blue-500" />
                            <p className="text-sm text-pres-text-secondary transition-colors">Cargando datos del CDP...</p>
                        </div>
                    </CardContent>
                </Card>
            </div>
        )
    }

    // Error state
    if (error || !cdp) {
        return (
            <div className="space-y-4 p-6">
                <div className="flex items-center justify-between pb-4 border-b border-pres-border transition-colors">
                    <div>
                        <h1 className="text-2xl font-bold text-pres-text transition-colors">Error al cargar CDP</h1>
                        <p className="text-sm text-pres-text-secondary mt-1 transition-colors">No se pudo obtener la información</p>
                    </div>
                    {onCerrar && (
                        <Button onClick={handleCerrar} variant="ghost" size="sm" className="text-pres-text hover:bg-pres-bg-inset transition-colors">
                            Cerrar
                        </Button>
                    )}
                </div>

                <Card className="border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-900/10 transition-colors">
                    <CardContent className="py-8">
                        <div className="flex flex-col items-center justify-center space-y-4">
                            <AlertTriangle className="h-12 w-12 text-red-600 dark:text-red-500" />
                            <div className="text-center">
                                <h3 className="text-lg font-semibold text-red-900 dark:text-red-400">CDP no encontrado</h3>
                                <p className="text-sm text-red-700 dark:text-red-300 mt-2">
                                    {error instanceof Error ? error.message : 'El CDP solicitado no existe o no tiene permisos para verlo'}
                                </p>
                            </div>
                            <Button onClick={handleCerrar} variant="outline" className="mt-4 border-pres-border text-pres-text hover:bg-pres-bg-inset transition-colors">
                                Volver a la lista
                            </Button>
                        </div>
                    </CardContent>
                </Card>
            </div>
        )
    }

    return (
        <>
            <div className="space-y-6 p-6">
                {/* Header con acciones */}
                <CDPDetalleHeader
                    cdp={cdp}
                    onEditar={handleEditar}
                    onCertificar={handleCertificar}
                    onAnular={handleAnular}
                    onDuplicar={handleDuplicar}
                    onImprimir={handleImprimir}
                    onCerrar={onCerrar || handleCerrar}
                    onIniciarProceso={handleIniciarProceso}
                />

                {/* Contenido principal */}
                <CDPDetalleContent cdp={cdp} />

                {/* Historial y auditoría */}
                <CDPDetalleHistorial cdp={cdp} />
            </div>

            {/* Modal de vista de impresión */}
            {mostrarVistaImpresion && cdp && (
                <VistaPreviewCDP
                    cdp={cdp}
                    onCerrar={() => setMostrarVistaImpresion(false)}
                />
            )}

            {/* Modal para iniciar proceso de contratación (SIA OBSERVA) */}
            {cdp && (
                <IniciarProcesoModal
                    cdp={cdp}
                    open={mostrarModalProceso}
                    onClose={() => setMostrarModalProceso(false)}
                />
            )}
        </>
    )
}

export default DetalleCDPPage
