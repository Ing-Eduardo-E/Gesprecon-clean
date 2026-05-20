/**
 * Componente de historial y auditoría para CDP
 * Muestra timeline de cambios de estado y datos de auditoría
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Clock, User, AlertCircle } from 'lucide-react'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { EstadoCDP } from '../types/cdp.types'

interface CDPDetalleHistorialProps {
    cdp: DisponibilidadPresupuestal
}

const CDPDetalleHistorial: React.FC<CDPDetalleHistorialProps> = ({ cdp }) => {
    const formatearFecha = (fecha?: string) => {
        if (!fecha) return 'N/A'
        return new Date(fecha).toLocaleString('es-CO', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        })
    }

    // Construir timeline de eventos
    const eventos = []

    if (cdp.fecha_elaboracion) {
        eventos.push({
            tipo: 'Elaborado',
            fecha: cdp.fecha_elaboracion,
            usuario: cdp.elaborado_por,
            color: 'blue'
        })
    }

    if (cdp.fecha_expedicion && cdp.estado === EstadoCDP.CERTIFICADO) {
        eventos.push({
            tipo: 'Certificado',
            fecha: cdp.fecha_expedicion,
            usuario: cdp.expedido_por,
            color: 'green'
        })
    }

    if (cdp.fecha_anulacion && cdp.estado === EstadoCDP.ANULADO) {
        eventos.push({
            tipo: 'Anulado',
            fecha: cdp.fecha_anulacion,
            usuario: cdp.anulado_por,
            color: 'red',
            motivo: cdp.motivo_anulacion
        })
    }

    return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Timeline de Estados */}
            <Card className="border-pres-border bg-pres-bg-card transition-colors">
                <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text">
                        <Clock className="h-5 w-5" />
                        Historial de Estados
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    {eventos.length > 0 ? (
                        <div className="space-y-4">
                            {eventos.map((evento, index) => (
                                <div key={index} className="flex gap-3">
                                    {/* Indicador de línea */}
                                    <div className="flex flex-col items-center">
                                        <div
                                            className={`w-3 h-3 rounded-full ${evento.color === 'blue' ? 'bg-blue-500' :
                                                evento.color === 'green' ? 'bg-green-500' :
                                                    'bg-red-500'
                                                }`}
                                        />
                                        {index < eventos.length - 1 && (
                                            <div className="w-0.5 h-full bg-gray-300 mt-1" />
                                        )}
                                    </div>

                                    {/* Contenido del evento */}
                                    <div className="flex-1 pb-4">
                                        <div className="flex items-center gap-2">
                                            <span className="font-semibold text-sm text-pres-text">{evento.tipo}</span>
                                            <span className="text-xs text-pres-text-secondary">
                                                {formatearFecha(evento.fecha)}
                                            </span>
                                        </div>
                                        {evento.usuario && (
                                            <p className="text-sm text-pres-text-secondary mt-1 flex items-center gap-1">
                                                <User className="h-3 w-3" />
                                                {evento.usuario}
                                            </p>
                                        )}
                                        {evento.motivo && (
                                            <div className="mt-2 p-2 bg-red-50 dark:bg-red-900/10 border border-red-200 dark:border-red-900/30 rounded text-xs transition-colors">
                                                <p className="font-semibold text-red-800 dark:text-red-400 flex items-center gap-1">
                                                    <AlertCircle className="h-3 w-3" />
                                                    Motivo de anulación:
                                                </p>
                                                <p className="text-red-700 dark:text-red-300 mt-1">{evento.motivo}</p>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <p className="text-sm text-pres-text-muted text-center py-4">
                            No hay eventos registrados
                        </p>
                    )}
                </CardContent>
            </Card>

            {/* Información de Auditoría */}
            <Card className="border-pres-border bg-pres-bg-card transition-colors">
                <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text">
                        <User className="h-5 w-5" />
                        Información de Auditoría
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="space-y-3">
                        {/* Creación */}
                        <div className="border-b border-pres-border pb-3">
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Creación</p>
                            <div className="mt-2 space-y-1">
                                <div className="flex justify-between text-sm">
                                    <span className="text-pres-text-secondary">Fecha:</span>
                                    <span className="font-medium text-pres-text">{formatearFecha(cdp.created_at)}</span>
                                </div>
                                {cdp.created_by && (
                                    <div className="flex justify-between text-sm">
                                        <span className="text-pres-text-secondary">Usuario:</span>
                                        <span className="font-medium text-pres-text">{cdp.created_by}</span>
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Última Actualización */}
                        <div className="border-b border-pres-border pb-3">
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Última Actualización</p>
                            <div className="mt-2 space-y-1">
                                <div className="flex justify-between text-sm">
                                    <span className="text-pres-text-secondary">Fecha:</span>
                                    <span className="font-medium text-pres-text">{formatearFecha(cdp.updated_at)}</span>
                                </div>
                                {cdp.updated_by && (
                                    <div className="flex justify-between text-sm">
                                        <span className="text-pres-text-secondary">Usuario:</span>
                                        <span className="font-medium text-pres-text">{cdp.updated_by}</span>
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Estado Actual */}
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Estado Actual</p>
                            <div className="mt-2 space-y-1">
                                <div className="flex justify-between text-sm">
                                    <span className="text-pres-text-secondary">Estado:</span>
                                    <span className="font-medium text-pres-text">{cdp.estado}</span>
                                </div>
                                <div className="flex justify-between text-sm">
                                    <span className="text-pres-text-secondary">Activo:</span>
                                    <span className="font-medium text-pres-text">{cdp.activo ? 'Sí' : 'No'}</span>
                                </div>
                                {cdp.dias_vigencia !== undefined && (
                                    <div className="flex justify-between text-sm">
                                        <span className="text-pres-text-secondary">Días de vigencia:</span>
                                        <span className="font-medium text-pres-text">{cdp.dias_vigencia} días</span>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}

export default CDPDetalleHistorial
