/**
 * Componente de contenido para vista de detalle del CDP
 * Muestra toda la información del CDP organizada en secciones
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { FileText, DollarSign, Users, Info } from 'lucide-react'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { TIPO_OPERACION_LABELS, SITUACION_FONDOS_LABELS } from '../types/cdp.types'
import { formatISODate } from '@/utils/dateUtils'

interface CDPDetalleContentProps {
    cdp: DisponibilidadPresupuestal
}

const CDPDetalleContent: React.FC<CDPDetalleContentProps> = ({ cdp }) => {
    const formatearValor = (valor?: number): string => {
        if (!valor) return '$0'
        return new Intl.NumberFormat('es-CO', {
            style: 'currency',
            currency: 'COP',
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(valor)
    }

    const formatearFecha = (fecha?: string): string => {
        if (!fecha) return 'N/A'
        return formatISODate(fecha, {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        })
    }

    return (
        <div className="space-y-4">
            {/* Información General */}
            <Card className="bg-pres-bg-card border-pres-border transition-colors">
                <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text">
                        <FileText className="h-5 w-5" />
                        Información General
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Número CDP</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">{cdp.numero_cdp || 'N/A'}</p>
                        </div>
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Vigencia Fiscal</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">{cdp.vigencia_fiscal || cdp.vigencia || 'N/A'}</p>
                        </div>
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Fecha de Expedición</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">{formatearFecha(cdp.fecha_expedicion || cdp.fecha_elaboracion)}</p>
                        </div>
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Tipo de Operación</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">
                                {TIPO_OPERACION_LABELS[cdp.tipo_operacion as keyof typeof TIPO_OPERACION_LABELS] || cdp.tipo_operacion}
                            </p>
                        </div>
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Valor Total</p>
                            <p className="text-sm font-bold text-green-700 dark:text-green-400 mt-1">{formatearValor(cdp.valor_solicitado)}</p>
                        </div>
                        <div>
                            <p className="text-xs font-semibold text-pres-text-secondary uppercase">Dependencia Solicitante</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">{cdp.dependencia_solicitante || 'N/A'}</p>
                        </div>
                    </div>

                    {/* Objeto del Gasto */}
                    <div className="mt-4 pt-4 border-t border-pres-border">
                        <p className="text-xs font-semibold text-pres-text-secondary uppercase">Objeto del Gasto</p>
                        <p className="text-sm mt-2 text-justify leading-relaxed text-pres-text">{cdp.objeto_gasto}</p>
                    </div>
                </CardContent>
            </Card>

            {/* Detalles Presupuestales */}
            <Card className="bg-pres-bg-card border-pres-border transition-colors">
                <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text">
                        <DollarSign className="h-5 w-5" />
                        Detalles Presupuestales
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    {cdp.detalles && cdp.detalles.length > 0 ? (
                        <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                                <thead className="bg-pres-bg-inset border-b-2 border-pres-border">
                                    <tr>
                                        <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary">Código Rubro</th>
                                        <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary">Nombre Rubro</th>
                                        <th className="text-right py-2 px-3 font-semibold text-pres-text-secondary">Valor</th>
                                        <th className="text-right py-2 px-3 font-semibold text-pres-text-secondary">Porcentaje</th>
                                        {cdp.detalles?.some(d => d.fuente_financiacion) && (
                                            <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary">Fuente</th>
                                        )}
                                        {cdp.detalles?.some(d => d.centro_costos) && (
                                            <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary">Centro Costos</th>
                                        )}
                                    </tr>
                                </thead>
                                <tbody>
                                    {cdp.detalles.map((detalle, index) => (
                                        <tr key={index} className="border-b border-pres-border hover:bg-pres-bg-inset">
                                            <td className="py-2 px-3 font-mono text-xs text-pres-text">
                                                {detalle.rubro_codigo || detalle.rubro?.codigo_completo || 'N/A'}
                                            </td>
                                            <td className="py-2 px-3 text-pres-text">
                                                {detalle.rubro_nombre || detalle.rubro?.nombre_cuenta || 'N/A'}
                                            </td>
                                            <td className="py-2 px-3 text-right font-medium text-pres-text">
                                                {formatearValor(detalle.valor)}
                                            </td>
                                            <td className="py-2 px-3 text-right text-pres-text">
                                                {detalle.porcentaje ? `${Number(detalle.porcentaje).toFixed(2)}%` : 'N/A'}
                                            </td>
                                            {cdp.detalles?.some(d => d.fuente_financiacion) && (
                                                <td className="py-2 px-3 text-xs text-pres-text">
                                                    {detalle.fuente_financiacion || '-'}
                                                </td>
                                            )}
                                            {cdp.detalles?.some(d => d.centro_costos) && (
                                                <td className="py-2 px-3 text-xs text-pres-text">
                                                    {detalle.centro_costos || '-'}
                                                </td>
                                            )}
                                        </tr>
                                    ))}
                                </tbody>
                                <tfoot className="bg-pres-bg-inset border-t-2 border-pres-border text-pres-text">
                                    <tr>
                                        <td colSpan={2} className="py-2 px-3 font-bold text-right">TOTAL:</td>
                                        <td className="py-2 px-3 text-right font-bold text-green-700 dark:text-green-400">
                                            {formatearValor(cdp.valor_solicitado)}
                                        </td>
                                        <td className="py-2 px-3 text-right font-bold">100.00%</td>
                                        {cdp.detalles?.some(d => d.fuente_financiacion) && <td></td>}
                                        {cdp.detalles?.some(d => d.centro_costos) && <td></td>}
                                    </tr>
                                </tfoot>
                            </table>
                        </div>
                    ) : (
                        <div className="space-y-2 text-pres-text">
                            <div className="flex justify-between">
                                <span className="text-sm text-pres-text-secondary">Código Rubro:</span>
                                <span className="text-sm font-mono font-medium">
                                    {cdp.rubro_presupuestal_codigo || cdp.rubro_codigo_completo || 'N/A'}
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-sm text-pres-text-secondary">Nombre Rubro:</span>
                                <span className="text-sm font-medium">
                                    {cdp.rubro_presupuestal_nombre || 'N/A'}
                                </span>
                            </div>
                            <div className="flex justify-between pt-2 border-t border-pres-border">
                                <span className="text-sm font-semibold">Valor:</span>
                                <span className="text-sm font-bold text-green-700 dark:text-green-400">
                                    {formatearValor(cdp.valor_solicitado)}
                                </span>
                            </div>
                        </div>
                    )}
                </CardContent>
            </Card>

            {/* Responsables */}
            <Card className="bg-pres-bg-card border-pres-border transition-colors">
                <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text">
                        <Users className="h-5 w-5" />
                        Responsables
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="p-3 bg-blue-50 dark:bg-blue-900/10 border border-blue-200 dark:border-blue-900/30 rounded transition-colors">
                            <p className="text-xs font-semibold text-blue-800 dark:text-blue-400 uppercase">Elaborado Por</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">{cdp.elaborado_por_nombre || cdp.elaborado_por || 'N/A'}</p>
                            {cdp.fecha_elaboracion && (
                                <p className="text-xs text-blue-600 dark:text-blue-500 mt-1">
                                    {formatearFecha(cdp.fecha_elaboracion)}
                                </p>
                            )}
                        </div>
                        <div className="p-3 bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/50 rounded transition-colors">
                            <p className="text-xs font-semibold text-emerald-800 dark:text-emerald-300 uppercase">Responsable Presupuesto</p>
                            <p className="text-sm font-medium mt-1 text-pres-text">{cdp.responsable_presupuesto_nombre || cdp.responsable_presupuesto || 'N/A'}</p>
                            {cdp.cargo_responsable && (
                                <p className="text-xs text-emerald-600 dark:text-emerald-400 mt-1">{cdp.cargo_responsable}</p>
                            )}
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* Información Adicional */}
            <Card className="bg-pres-bg-card border-pres-border transition-colors">
                <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text">
                        <Info className="h-5 w-5" />
                        Información Adicional
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="space-y-4 text-pres-text">
                        {/* Observaciones */}
                        {cdp.observaciones && (
                            <div>
                                <p className="text-xs font-semibold text-pres-text-secondary uppercase">Observaciones</p>
                                <p className="text-sm mt-2 text-justify leading-relaxed bg-pres-bg-inset p-3 rounded border border-pres-border transition-colors">
                                    {cdp.observaciones}
                                </p>
                            </div>
                        )}

                        {/* BPIN */}
                        {cdp.bpin_info && (
                            <div className="mt-3 border-t border-pres-border pt-3">
                                <p className="pres-code text-pres-text-secondary text-[10px] mb-1">PROYECTO BPIN</p>
                                <div className="grid grid-cols-2 gap-1">
                                    <div>
                                        <span className="text-[9px] text-pres-text-muted">Código</span>
                                        <p className="text-[11px] font-mono text-pres-text">{cdp.bpin_info.codigo_bpin ?? '—'}</p>
                                    </div>
                                    {cdp.bpin_info.producto_meta && (
                                        <div>
                                            <span className="text-[9px] text-pres-text-muted">Producto / Meta</span>
                                            <p className="text-[11px] text-pres-text">{cdp.bpin_info.producto_meta}</p>
                                        </div>
                                    )}
                                    {cdp.bpin_info.meta_fisica && (
                                        <div>
                                            <span className="text-[9px] text-pres-text-muted">Meta física</span>
                                            <p className="text-[11px] text-pres-text">
                                                {cdp.bpin_info.meta_fisica} {cdp.bpin_info.unidad_medida}
                                            </p>
                                        </div>
                                    )}
                                </div>
                            </div>
                        )}

                        {/* Situación de Fondos y Vigencia */}
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4 border-t border-pres-border">
                            {cdp.situacion_fondos && (
                                <div>
                                    <p className="text-xs font-semibold text-pres-text-secondary uppercase">Situación de Fondos</p>
                                    <p className="text-sm font-medium mt-1 text-pres-text">
                                        {SITUACION_FONDOS_LABELS[cdp.situacion_fondos as keyof typeof SITUACION_FONDOS_LABELS] || cdp.situacion_fondos}
                                    </p>
                                </div>
                            )}
                            {cdp.dias_vigencia_cdp && (
                                <div>
                                    <p className="text-xs font-semibold text-pres-text-secondary uppercase">Días de Vigencia</p>
                                    <p className="text-sm font-medium mt-1 text-pres-text">{cdp.dias_vigencia_cdp} días</p>
                                </div>
                            )}
                            {cdp.fecha_vencimiento && (
                                <div>
                                    <p className="text-xs font-semibold text-pres-text-secondary uppercase">Fecha Vencimiento</p>
                                    <p className="text-sm font-medium mt-1 text-pres-text">{formatearFecha(cdp.fecha_vencimiento)}</p>
                                </div>
                            )}
                        </div>

                        {/* Vigencias Futuras */}
                        {cdp.requiere_vigencias_futuras && cdp.vigencias_futuras && cdp.vigencias_futuras.length > 0 && (
                            <div className="pt-4 border-t border-pres-border">
                                <p className="text-xs font-semibold text-pres-text-secondary uppercase mb-3">Vigencias Futuras</p>
                                <div className="overflow-x-auto">
                                    <table className="w-full text-sm">
                                        <thead className="bg-pres-bg-inset border-b border-pres-border">
                                            <tr>
                                                <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary">Vigencia</th>
                                                <th className="text-right py-2 px-3 font-semibold text-pres-text-secondary">Valor</th>
                                                <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary">Descripción</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {cdp.vigencias_futuras.map((vf, index) => (
                                                <tr key={index} className="border-b border-pres-border hover:bg-pres-bg-inset/50 transition-colors">
                                                    <td className="py-2 px-3 text-pres-text">{vf.vigencia}</td>
                                                    <td className="py-2 px-3 text-right font-medium text-pres-text">
                                                        {formatearValor(vf.valor)}
                                                    </td>
                                                    <td className="py-2 px-3 text-xs text-pres-text">{vf.descripcion || '-'}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        )}
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}

export default CDPDetalleContent
