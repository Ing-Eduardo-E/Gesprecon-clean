/**
 * Modal para mostrar detalles completos de un Pago Presupuestal
 * Incluye información de la OP, beneficiario, rubros afectados e impresión
 * Sigue el patrón de DetalleOP.tsx
 */
import React, { useState, useEffect } from 'react'
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
    X,
    FileText,
    User,
    CreditCard,
    Printer,
    Banknote,
    Building2,
    Hash,
    Clock,
} from 'lucide-react'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { ImpactoContable } from '@/components/shared/impacto-contable'
import type { PP } from '../types/pp.types'
import { LABELS_ESTADO_PP, LABELS_MEDIO_PAGO } from '../types/pp.types'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'
import { responsablesService } from '@/modules/presupuestal/responsables/services/responsables.service'
import type { ResponsableLista } from '@/modules/presupuestal/responsables/types/responsables.types'
import { logger } from '@/utils/logger'

const pagoColors = getWorkflowColors('pago')

interface DetallePPModalProps {
    isOpen: boolean
    onClose: () => void
    pp: PP | null
}

export function DetallePPModal({ isOpen, onClose, pp }: DetallePPModalProps) {
    const [mostrarVistaPrevia, setMostrarVistaPrevia] = useState(false)
    const [empresa, setEmpresa] = useState<Empresa | null>(null)
    const [responsables, setResponsables] = useState<ResponsableLista[]>([])

    // Cargar datos de la empresa
    useEffect(() => {
        if (isOpen) {
            const cargarEmpresa = async () => {
                try {
                    const datosEmpresa = await empresaService.getEmpresa()
                    setEmpresa(datosEmpresa)
                } catch (error) {
                    logger.error('Error al cargar datos de empresa:', error)
                }
            }

            const cargarResponsables = async () => {
                try {
                    const data = await responsablesService.listarActivos()
                    setResponsables(data)
                } catch (error) {
                    logger.error('Error al cargar responsables:', error)
                }
            }

            cargarEmpresa()
            cargarResponsables()
        }
    }, [isOpen])

    if (!pp) return null

    // Función helper para formatear fechas
    const formatFecha = (fecha?: string) => {
        if (!fecha) return 'N/A'
        try {
            return format(new Date(fecha), 'dd/MM/yyyy', { locale: es })
        } catch {
            return fecha
        }
    }

    // Formatear valor monetario
    const formatCurrency = (amount: number): string => {
        return new Intl.NumberFormat('es-CO', {
            style: 'currency',
            currency: 'COP',
            minimumFractionDigits: 2,
        }).format(amount)
    }

    // Formatear valor sin símbolo de moneda (para reportes)
    const formatearValor = (valor: number | undefined): string => {
        if (!valor) return '0'
        const valorStr = Math.floor(valor).toString()
        const partes = []
        let contador = 0

        for (let i = valorStr.length - 1; i >= 0; i--) {
            if (contador === 3) {
                partes.unshift('.')
                contador = 0
            }
            partes.unshift(valorStr[i])
            contador++
        }

        return partes.join('')
    }

    // Convertir número a letras
    const numeroALetras = (numero: number | undefined): string => {
        if (!numero) return 'CERO'

        const entero = Math.floor(numero)

        const unidades = ['', 'UNO', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE']
        const decenas = ['', '', 'VEINTE', 'TREINTA', 'CUARENTA', 'CINCUENTA', 'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA']
        const especiales = ['DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE', 'QUINCE', 'DIECISÉIS', 'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE']
        const centenas = ['', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS', 'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS', 'NOVECIENTOS']

        const convertirGrupo = (n: number): string => {
            if (n === 0) return ''
            if (n === 100) return 'CIEN'

            let resultado = ''
            const c = Math.floor(n / 100)
            const d = Math.floor((n % 100) / 10)
            const u = n % 10

            if (c > 0) resultado += centenas[c] + ' '

            if (d === 1) {
                resultado += especiales[u] + ' '
            } else {
                if (d > 0) resultado += decenas[d]
                if (d > 1 && u > 0) resultado += ' Y '
                if (u > 0 && d !== 1) resultado += unidades[u]
            }

            return resultado.trim()
        }

        const millones = Math.floor(entero / 1000000)
        const miles = Math.floor((entero % 1000000) / 1000)
        const resto = entero % 1000

        let resultado = ''

        if (millones > 0) {
            if (millones === 1) {
                resultado += 'UN MILLÓN '
            } else {
                resultado += convertirGrupo(millones) + ' MILLONES '
            }
        }

        if (miles > 0) {
            if (miles === 1) {
                resultado += 'MIL '
            } else {
                resultado += convertirGrupo(miles) + ' MIL '
            }
        }

        if (resto > 0) {
            resultado += convertirGrupo(resto)
        }

        return resultado.trim() || 'CERO'
    }

    // Función para obtener el color del badge según el estado
    const getEstadoBadge = (estado: string) => {
        const colores = {
            ELABORADO: 'bg-yellow-100 text-yellow-800',
            PAGADO: 'bg-green-100 text-green-800',
            ANULADO: 'bg-red-100 text-red-800',
        }
        return colores[estado as keyof typeof colores] || 'bg-gray-100 text-gray-800'
    }

    // Función para obtener el color del medio de pago
    const getMedioPagoBadge = (medio: string) => {
        const colores: Record<string, string> = {
            TRANSFERENCIA: 'bg-blue-100 text-blue-800',
            CHEQUE: 'bg-orange-100 text-orange-800',
            EFECTIVO: 'bg-green-100 text-green-800',
            CONSIGNACION: 'bg-cyan-100 text-cyan-800',
            NOTA_CREDITO: 'bg-gray-100 text-gray-800',
        }
        return colores[medio] || 'bg-gray-100 text-gray-800'
    }

    // Handler para imprimir
    const handleImprimir = () => {
        setMostrarVistaPrevia(true)
    }

    // Obtener responsables
    const responsablePP = responsables.find(
        (r) =>
            r.rol_en_rp === 'ELABORO' ||
            r.rol_en_rp === 'ELABORA' ||
            r.rol_en_rp_display?.toLowerCase().includes('elabor')
    )

    const responsableAprueba = responsables.find(
        (r) =>
            r.rol_en_rp === 'APROBO' ||
            r.rol_en_rp === 'APRUEBA' ||
            r.rol_en_rp === 'REVISO' ||
            r.rol_en_rp_display?.toLowerCase().includes('aprob') ||
            r.rol_en_rp_display?.toLowerCase().includes('revis')
    )

    return (
        <>
            <Dialog open={isOpen && !mostrarVistaPrevia} onOpenChange={(open) => !open && onClose()}>
                <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto bg-pres-bg-card transition-colors">
                    <DialogHeader>
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-full bg-teal-100 dark:bg-teal-900/40 flex items-center justify-center">
                                    <Banknote className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                                </div>
                                <div>
                                    <DialogTitle className="text-xl text-pres-text transition-colors">
                                        Detalle de Pago Presupuestal
                                    </DialogTitle>
                                    <p className="text-sm text-pres-text-secondary transition-colors">{pp.numero_pp}</p>
                                </div>
                            </div>
                            <div className="flex items-center gap-2">
                                <Button variant="outline" size="sm" onClick={handleImprimir} className="gap-2">
                                    <Printer className="h-4 w-4" />
                                    Imprimir
                                </Button>
                            </div>
                        </div>
                    </DialogHeader>

                    <div className="space-y-6 mt-4">
                        {/* Estado y Medio de Pago */}
                        <div className="flex items-center justify-between p-4 bg-pres-bg-inset rounded-lg">
                            <div className="flex items-center gap-4">
                                <div className="flex items-center gap-2">
                                    <span className="text-sm font-medium text-pres-text-secondary transition-colors">Estado:</span>
                                    <Badge className={cn('text-sm', getEstadoBadge(pp.estado))}>
                                        {LABELS_ESTADO_PP[pp.estado]}
                                    </Badge>
                                </div>
                                <div className="flex items-center gap-2">
                                    <span className="text-sm font-medium text-pres-text-secondary transition-colors">Medio de Pago:</span>
                                    <Badge className={cn('text-sm', getMedioPagoBadge(pp.medio_pago))}>
                                        {LABELS_MEDIO_PAGO[pp.medio_pago]}
                                    </Badge>
                                </div>
                            </div>
                            <div className="text-right">
                                <p className="text-2xl font-bold text-teal-600 dark:text-teal-400">{formatCurrency(pp.valor_pago)}</p>
                            </div>
                        </div>

                        {/* Información General */}
                        <Card className="border-pres-border bg-pres-bg-card">
                            <CardHeader className="pb-3">
                                <CardTitle className="text-lg flex items-center gap-2 text-pres-text transition-colors">
                                    <FileText className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                                    Información General
                                </CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                                    <div>
                                        <span className="text-sm font-medium text-pres-text-secondary transition-colors">Número PP</span>
                                        <p className="font-semibold text-pres-text transition-colors">{pp.numero_pp}</p>
                                    </div>
                                    <div>
                                        <span className="text-sm font-medium text-pres-text-secondary transition-colors">OP Asociada</span>
                                        <p className="font-semibold text-teal-600 dark:text-teal-400">{pp.numero_op}</p>
                                    </div>
                                    <div>
                                        <span className="text-sm font-medium text-pres-text-secondary transition-colors">Vigencia Fiscal</span>
                                        <p className="font-semibold text-pres-text transition-colors">{pp.vigencia_fiscal}</p>
                                    </div>
                                    <div>
                                        <span className="text-sm font-medium text-pres-text-secondary transition-colors">Fecha de Pago</span>
                                        <p className="font-semibold text-pres-text transition-colors">{formatFecha(pp.fecha_expedicion)}</p>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* Concepto del Pago */}
                        <Card className="border-pres-border bg-pres-bg-card">
                            <CardHeader className="pb-3">
                                <CardTitle className="text-lg text-pres-text transition-colors">Concepto del Pago</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <p className="text-pres-text-secondary transition-colors whitespace-pre-wrap">{pp.concepto_pago}</p>
                            </CardContent>
                        </Card>

                        {/* Beneficiario */}
                        <Card className="border-pres-border bg-pres-bg-card">
                            <CardHeader className="pb-3">
                                <CardTitle className="text-lg flex items-center gap-2 text-pres-text transition-colors">
                                    <User className="w-5 h-5 text-blue-600" />
                                    Beneficiario
                                </CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    <div>
                                        <span className="text-sm font-medium text-pres-text-secondary transition-colors">Nombre / Razón Social</span>
                                        <p className="font-semibold text-pres-text transition-colors">{pp.beneficiario_nombre}</p>
                                    </div>
                                    <div>
                                        <span className="text-sm font-medium text-pres-text-secondary transition-colors">Documento</span>
                                        <p className="font-semibold text-pres-text transition-colors">{pp.beneficiario_documento}</p>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* Información Bancaria (si aplica) */}
                        {(pp.banco || pp.numero_cuenta) && (
                            <Card className="border-pres-border bg-pres-bg-card">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text transition-colors">
                                        <CreditCard className="w-5 h-5 text-emerald-600" />
                                        Información Bancaria
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                                        {pp.banco && (
                                            <div>
                                                <span className="text-sm font-medium text-pres-text-secondary transition-colors">Banco</span>
                                                <p className="font-semibold text-pres-text transition-colors">{pp.banco}</p>
                                            </div>
                                        )}
                                        {pp.tipo_cuenta && (
                                            <div>
                                                <span className="text-sm font-medium text-pres-text-secondary transition-colors">Tipo de Cuenta</span>
                                                <p className="font-semibold text-pres-text transition-colors">{pp.tipo_cuenta}</p>
                                            </div>
                                        )}
                                        {pp.numero_cuenta && (
                                            <div>
                                                <span className="text-sm font-medium text-pres-text-secondary transition-colors">Número de Cuenta</span>
                                                <p className="font-semibold text-pres-text transition-colors font-mono">{pp.numero_cuenta}</p>
                                            </div>
                                        )}
                                        {pp.titular_cuenta && (
                                            <div>
                                                <span className="text-sm font-medium text-pres-text-secondary transition-colors">Titular</span>
                                                <p className="font-semibold text-pres-text transition-colors">{pp.titular_cuenta}</p>
                                            </div>
                                        )}
                                    </div>
                                </CardContent>
                            </Card>
                        )}

                        {/* Comprobante de Tesorería */}
                        {pp.numero_comprobante_pago && (
                            <Card className="border-pres-border bg-pres-bg-card">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-lg flex items-center gap-2 text-pres-text transition-colors">
                                        <Hash className="w-5 h-5 text-orange-600" />
                                        Comprobante de Tesorería
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <p className="font-semibold text-pres-text transition-colors font-mono text-lg">
                                        {pp.numero_comprobante_pago}
                                    </p>
                                </CardContent>
                            </Card>
                        )}

                        {/* Rubros Afectados */}
                        <Card className="border-pres-border bg-pres-bg-card">
                            <CardHeader className="pb-3">
                                <CardTitle className="text-lg flex items-center gap-2 text-pres-text transition-colors">
                                    <Building2 className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                                    Rubros Presupuestales Afectados
                                    {pp.detalles_rubro && pp.detalles_rubro.length > 0 && (
                                        <Badge variant="outline" className="ml-2">
                                            {pp.detalles_rubro.length} rubro(s)
                                        </Badge>
                                    )}
                                </CardTitle>
                            </CardHeader>
                            <CardContent>
                                {pp.detalles_rubro && pp.detalles_rubro.length > 0 ? (
                                    <div className="overflow-x-auto">
                                        <table className="w-full text-sm">
                                            <thead>
                                                <tr className="border-b-2 border-pres-border bg-pres-bg-inset">
                                                    <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary transition-colors">Código</th>
                                                    <th className="text-left py-2 px-3 font-semibold text-pres-text-secondary transition-colors">Nombre del Rubro</th>
                                                    <th className="text-right py-2 px-3 font-semibold text-pres-text-secondary transition-colors">Valor</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {pp.detalles_rubro.map((detalle, index) => (
                                                    <tr key={detalle.id || index} className="border-b border-pres-border hover:bg-teal-50 dark:hover:bg-teal-900/20">
                                                        <td className="py-2 px-3 font-mono text-teal-600 dark:text-teal-400">{detalle.codigo_rubro}</td>
                                                        <td className="py-2 px-3 text-pres-text-secondary transition-colors">{detalle.nombre_rubro}</td>
                                                        <td className="py-2 px-3 text-right font-semibold text-pres-text transition-colors">
                                                            {formatCurrency(detalle.valor)}
                                                        </td>
                                                    </tr>
                                                ))}
                                            </tbody>
                                            <tfoot>
                                                <tr className="bg-teal-50 dark:bg-teal-900/30 font-bold">
                                                    <td colSpan={2} className="py-2 px-3 text-right text-teal-600 dark:text-teal-400">
                                                        Total:
                                                    </td>
                                                    <td className="py-2 px-3 text-right text-teal-600 dark:text-teal-400">
                                                        {formatCurrency(pp.valor_pago)}
                                                    </td>
                                                </tr>
                                            </tfoot>
                                        </table>
                                    </div>
                                ) : (
                                    <div className="text-center py-6 text-pres-text-secondary transition-colors">
                                        <Building2 className="w-8 h-8 mx-auto mb-2 opacity-50" />
                                        <p>No hay detalles de rubros disponibles</p>
                                        <p className="text-xs mt-1">Los rubros se heredan de la OP asociada</p>
                                    </div>
                                )}
                            </CardContent>
                        </Card>

                        {/* Observaciones */}
                        {pp.observaciones && (
                            <Card className="border-pres-border bg-pres-bg-card transition-colors">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-lg text-pres-text transition-colors">Observaciones</CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <p className="text-pres-text-secondary transition-colors whitespace-pre-wrap">{pp.observaciones}</p>
                                </CardContent>
                            </Card>
                        )}

                        {/* Impacto Contable */}
                        <ImpactoContable
                            referenciaModulo="PRESUPUESTO_PAGO"
                            referenciaId={pp.id}
                            titulo="Impacto Contable — Egreso"
                        />

                        {/* Auditoría */}
                        <Card className="border-pres-border bg-pres-bg-card transition-colors">
                            <CardHeader className="pb-3">
                                <CardTitle className="text-lg flex items-center gap-2 text-pres-text transition-colors">
                                    <Clock className="w-5 h-5 text-pres-text-muted" />
                                    Auditoría
                                </CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                                    <div>
                                        <span className="font-medium text-pres-text-secondary transition-colors">Creado:</span>
                                        <p className="text-pres-text transition-colors">{formatFecha(pp.created_at)}</p>
                                    </div>
                                    <div>
                                        <span className="font-medium text-pres-text-secondary transition-colors">Elaborado Por:</span>
                                        <p className="text-pres-text transition-colors">{pp.elaborado_por}</p>
                                    </div>
                                    <div>
                                        <span className="font-medium text-pres-text-secondary transition-colors">Última Actualización:</span>
                                        <p className="text-pres-text transition-colors">{formatFecha(pp.updated_at)}</p>
                                    </div>
                                    {pp.pagado_por_nombre && (
                                        <div>
                                            <span className="font-medium text-pres-text-secondary transition-colors">Pagado Por:</span>
                                            <p className="text-pres-text transition-colors">{pp.pagado_por_nombre}</p>
                                        </div>
                                    )}
                                </div>
                            </CardContent>
                        </Card>

                        {/* Botón cerrar */}
                        <div className="flex justify-end pt-4 border-t">
                            <Button variant="outline" onClick={onClose}>
                                <X className="w-4 h-4 mr-2" />
                                Cerrar
                            </Button>
                        </div>
                    </div>
                </DialogContent>
            </Dialog>

            {/* Vista Previa para Impresión */}
            {mostrarVistaPrevia && (
                <VistaPreviewPP
                    pp={pp}
                    empresa={empresa}
                    responsableElabora={responsablePP}
                    responsableAprueba={responsableAprueba}
                    formatearValor={formatearValor}
                    numeroALetras={numeroALetras}
                    formatFecha={formatFecha}
                    onCerrar={() => setMostrarVistaPrevia(false)}
                />
            )}
        </>
    )
}

// Componente de Vista Previa para Impresión
interface VistaPreviewPPProps {
    pp: PP
    empresa: Empresa | null
    responsableElabora?: ResponsableLista
    responsableAprueba?: ResponsableLista
    formatearValor: (valor: number | undefined) => string
    numeroALetras: (numero: number | undefined) => string
    formatFecha: (fecha?: string) => string
    onCerrar: () => void
}

const VistaPreviewPP: React.FC<VistaPreviewPPProps> = ({
    pp,
    empresa,
    responsableElabora,
    responsableAprueba,
    formatearValor,
    numeroALetras,
    formatFecha,
    onCerrar,
}) => {
    const handleImprimir = () => {
        const contenidoImprimir = document.querySelector('.print-content-pp')

        if (!contenidoImprimir) {
            alert('No se pudo obtener el contenido para imprimir')
            return
        }

        const ventanaImpresion = window.open('', '_blank', 'width=800,height=600')

        if (ventanaImpresion) {
            ventanaImpresion.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <title>PP ${pp.numero_pp || 'Documento'}</title>
          <style>
            @page { margin: 1cm; size: 8.5in 11in; }
            @media print {
              html, body { margin: 0 !important; padding: 0.5cm !important; }
            }
            * { margin: 0; padding: 0; box-sizing: border-box; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
            body { font-family: ui-sans-serif, system-ui, sans-serif; line-height: 1.6; color: #000; font-size: 0.75rem; padding: 0.5rem; background: white; }
            .max-w-7xl { max-width: 80rem; margin: 0 auto; }
            .w-full { width: 100%; }
            .flex { display: flex; }
            .items-center { align-items: center; }
            .justify-center { justify-content: center; }
            .justify-between { justify-content: space-between; }
            .text-center { text-align: center; }
            .text-right { text-align: right; }
            .text-justify { text-align: justify; }
            .font-bold { font-weight: 700; }
            .font-semibold { font-weight: 600; }
            .font-mono { font-family: ui-monospace, monospace; }
            .uppercase { text-transform: uppercase; }
            .text-xs { font-size: 0.75rem; }
            .text-sm { font-size: 0.875rem; }
            .border { border-width: 1px; }
            .border-b-2 { border-bottom-width: 2px; }
            .border-gray-300 { border-color: #d1d5db; }
            .border-purple-800 { border-color: #6b21a8; }
            .rounded-lg { border-radius: 0.5rem; }
            .bg-white { background-color: #fff; }
            .bg-gray-50 { background-color: #f9fafb; }
            .bg-purple-50 { background-color: #faf5ff; }
            .bg-purple-600 { background-color: #7c3aed; }
            .text-white { color: #fff; }
            .text-gray-600 { color: #4b5563; }
            .text-gray-800 { color: #1f2937; }
            .text-purple-700 { color: #6d28d9; }
            .mb-2 { margin-bottom: 0.25rem; }
            .mb-3 { margin-bottom: 0.5rem; }
            .mb-4 { margin-bottom: 0.75rem; }
            .mb-6 { margin-bottom: 1rem; }
            .mt-2 { margin-top: 0.25rem; }
            .mt-3 { margin-top: 0.5rem; }
            .mt-4 { margin-top: 0.75rem; }
            .mt-6 { margin-top: 1rem; }
            .mt-20 { margin-top: 3rem; }
            .px-2 { padding: 0 0.25rem; }
            .px-3 { padding: 0 0.5rem; }
            .py-2 { padding: 0.25rem 0; }
            .py-3 { padding: 0.5rem 0; }
            .pb-4 { padding-bottom: 0.5rem; }
            .gap-4 { gap: 0.5rem; }
            .gap-16 { gap: 2rem; }
            .w-1\\/5 { width: 20%; }
            .w-1\\/2 { width: 50%; }
            .w-56 { width: 14rem; }
            .w-24 { width: 4rem; }
            .h-20 { height: 3.5rem; }
            table { width: 100%; border-collapse: collapse; font-size: 0.65rem; }
            th { text-align: left; padding: 0.2rem 0.3rem; font-weight: 700; font-size: 0.65rem; }
            th:last-child { text-align: right; }
            td { padding: 0.15rem 0.3rem; font-size: 0.65rem; }
            tbody tr { border-bottom: 1px solid #d1d5db; }
            .print-firmas { page-break-inside: avoid; }
            .watermark-anulada { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%) rotate(-35deg); font-size: 100px; font-weight: bold; color: rgba(220, 38, 38, 0.15); text-transform: uppercase; letter-spacing: 15px; pointer-events: none; z-index: 1000; }
          </style>
        </head>
        <body>
          ${contenidoImprimir.innerHTML}
        </body>
        </html>
      `)

            ventanaImpresion.document.close()

            ventanaImpresion.onload = () => {
                setTimeout(() => {
                    ventanaImpresion.print()
                }, 250)
            }
        }
    }

    return (
        <div className="fixed inset-0 z-[9999] flex items-center justify-center">
            {/* Fondo semitransparente */}
            <div className="absolute inset-0 bg-black/70 z-[1]" onClick={onCerrar}></div>

            {/* Contenedor del reporte */}
            <div className="relative z-[2] bg-white w-[90%] max-w-[21cm] max-h-[90vh] overflow-y-auto rounded-lg shadow-2xl">
                {/* Barra de acciones */}
                <div className="flex justify-between items-center p-4 bg-gray-100 border-b border-gray-300 rounded-t-lg print:hidden">
                    <h3 className="text-lg font-bold text-gray-800">Vista Previa - Pago Presupuestal</h3>
                    <div className="flex gap-2">
                        <Button onClick={handleImprimir} variant="default" size="sm" className="gap-2">
                            <Printer className="h-4 w-4" />
                            Imprimir
                        </Button>
                        <Button onClick={onCerrar} variant="outline" size="sm" className="gap-2">
                            <X className="h-4 w-4" />
                            Cerrar
                        </Button>
                    </div>
                </div>

                {/* Contenido del reporte */}
                <div className="print-content-pp p-8 bg-white font-sans text-xs leading-relaxed text-black relative">
                    {/* Marca de agua para ANULADOS */}
                    {pp.estado === 'ANULADO' && <div className="watermark-anulada">ANULADO</div>}

                    <div className="max-w-7xl mx-auto">
                        {/* ENCABEZADO - Color morado para PP */}
                        <div className="w-full border-b-2 border-purple-800 pb-4 mb-6">
                            <div className="flex items-center gap-4">
                                {/* Logotipo */}
                                <div className="w-1/5 flex items-center justify-center">
                                    {empresa?.logotipo_url ? (
                                        <img
                                            src={empresa.logotipo_url}
                                            alt={`Logo ${empresa.nombre}`}
                                            className="w-24 h-20 object-contain rounded-lg"
                                        />
                                    ) : (
                                        <div className="w-24 h-20 bg-purple-600 rounded-lg flex items-center justify-center">
                                            <span className="text-white font-bold text-base">LOGO</span>
                                        </div>
                                    )}
                                </div>

                                {/* Datos de la Empresa */}
                                <div className="w-[45%] flex flex-col justify-center text-center px-2">
                                    <p className="mb-1 font-bold text-purple-700 text-[11px] leading-tight">
                                        {empresa?.nombre?.toUpperCase() || 'ENTIDAD PÚBLICA'}
                                    </p>
                                    <p className="text-purple-700 text-[9px] leading-tight">{empresa?.direccion || 'Dirección'}</p>
                                    <p className="text-purple-700 text-[9px] leading-tight mt-0.5">Tel: {empresa?.telefono || 'Teléfono'}</p>
                                </div>

                                {/* Nombre del Documento */}
                                <div className="w-[35%] flex flex-col items-center justify-center bg-purple-50 border-2 border-purple-800 py-3 px-4">
                                    <h1 className="text-center uppercase tracking-wide text-[11px] font-bold leading-tight text-purple-700">
                                        PAGO PRESUPUESTAL
                                    </h1>
                                    <p className="mt-2 text-center font-bold text-sm text-purple-700">{pp.numero_pp || 'PP-2025-0001'}</p>
                                    <p className="mt-1 text-center text-[9px] text-gray-600">
                                        Estado: {LABELS_ESTADO_PP[pp.estado]}
                                    </p>
                                </div>
                            </div>
                        </div>

                        {/* Fecha y Vigencia */}
                        <div className="flex justify-between mt-4 mb-3">
                            <p className="text-xs">
                                Vigencia Fiscal: <strong>{pp.vigencia_fiscal}</strong>
                            </p>
                            <p className="text-xs">Fecha de Pago: {formatFecha(pp.fecha_expedicion)}</p>
                        </div>

                        {/* Párrafo introductorio */}
                        <div className="mt-4 mb-3">
                            <p className="text-justify text-xs leading-normal">
                                Que se registra el presente Pago Presupuestal con cargo a la Obligación Presupuestal No.{' '}
                                <strong>{pp.numero_op || 'N/A'}</strong> de la vigencia fiscal <strong>{pp.vigencia_fiscal}</strong>,
                                por concepto de:
                            </p>
                        </div>

                        {/* Concepto del pago */}
                        <div className="mt-3 mb-3">
                            <p className="text-justify text-xs leading-normal font-bold break-words whitespace-normal">
                                {pp.concepto_pago?.toUpperCase() || 'CONCEPTO DEL PAGO'}
                            </p>
                        </div>

                        {/* Valor en letras */}
                        <div className="mt-3 mb-3">
                            <p className="text-xs">
                                Por Valor de:{' '}
                                <strong>
                                    {numeroALetras(pp.valor_pago)} PESOS M/CTE ($ {formatearValor(pp.valor_pago)})
                                </strong>
                            </p>
                        </div>

                        {/* Medio de Pago */}
                        <div className="mt-3 mb-3">
                            <p className="text-xs">
                                Medio de Pago: <strong>{LABELS_MEDIO_PAGO[pp.medio_pago]}</strong>
                                {pp.numero_comprobante_pago && (
                                    <span className="ml-4">
                                        Comprobante No.: <strong>{pp.numero_comprobante_pago}</strong>
                                    </span>
                                )}
                            </p>
                        </div>

                        {/* INFORMACIÓN DEL BENEFICIARIO */}
                        <div className="mt-6 mb-6">
                            <h3 className="text-xs font-bold mb-2 uppercase">Información del Beneficiario:</h3>
                            <table className="w-full border border-gray-300 text-xs">
                                <tbody>
                                    <tr className="border-b border-gray-300">
                                        <td className="py-2 px-3 font-semibold bg-gray-50 w-1/2">Nombre / Razón Social:</td>
                                        <td className="py-2 px-3">{pp.beneficiario_nombre || 'N/A'}</td>
                                    </tr>
                                    <tr className="border-b border-gray-300">
                                        <td className="py-2 px-3 font-semibold bg-gray-50">Documento de Identificación:</td>
                                        <td className="py-2 px-3">{pp.beneficiario_documento || 'N/A'}</td>
                                    </tr>
                                    {pp.banco && (
                                        <tr className="border-b border-gray-300">
                                            <td className="py-2 px-3 font-semibold bg-gray-50">Banco:</td>
                                            <td className="py-2 px-3">{pp.banco}</td>
                                        </tr>
                                    )}
                                    {pp.numero_cuenta && (
                                        <tr className="border-b border-gray-300">
                                            <td className="py-2 px-3 font-semibold bg-gray-50">Cuenta Bancaria:</td>
                                            <td className="py-2 px-3">
                                                {pp.tipo_cuenta} - {pp.numero_cuenta}
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>

                        {/* DETALLE PRESUPUESTAL */}
                        <div className="mt-6 mb-3">
                            <p className="text-xs font-bold">De acuerdo con el siguiente detalle presupuestal:</p>
                        </div>

                        {/* Tabla de rubros */}
                        <div className="mt-4 mb-10">
                            <table className="w-full border-collapse text-xs">
                                <thead className="border-b-2 border-gray-800">
                                    <tr>
                                        <th className="text-left py-2 px-2 font-bold w-1/4">Rubro</th>
                                        <th className="text-left py-2 px-2 font-bold w-2/4">Concepto</th>
                                        <th className="text-right py-2 px-2 font-bold w-1/4">Valor</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {pp.detalles_rubro && pp.detalles_rubro.length > 0 ? (
                                        pp.detalles_rubro.map((detalle, index) => (
                                            <tr key={detalle.id || index} className="border-b border-gray-300 bg-purple-50">
                                                <td className="py-1.5 px-2 text-xs font-mono">{detalle.codigo_rubro}</td>
                                                <td className="py-1.5 px-2 text-xs text-left">{detalle.nombre_rubro}</td>
                                                <td className="py-1.5 px-2 text-xs text-right font-semibold">
                                                    $ {formatearValor(detalle.valor)}
                                                </td>
                                            </tr>
                                        ))
                                    ) : (
                                        <tr className="border-b border-gray-300 bg-purple-50">
                                            <td className="py-1.5 px-2 text-xs font-mono">-</td>
                                            <td className="py-1.5 px-2 text-xs text-left">{pp.concepto_pago || 'Valor del Pago'}</td>
                                            <td className="py-1.5 px-2 text-xs text-right font-semibold">
                                                $ {formatearValor(pp.valor_pago)}
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>

                        {/* Observaciones */}
                        {pp.observaciones && (
                            <div className="mt-6 mb-6">
                                <h3 className="text-xs font-bold mb-2 uppercase">Observaciones:</h3>
                                <p className="text-xs text-gray-700 border border-gray-300 rounded p-3 bg-gray-50">
                                    {pp.observaciones}
                                </p>
                            </div>
                        )}

                        {/* Sección de firmas */}
                        <div className="mt-20 mb-6 print:break-inside-avoid">
                            <div className="flex justify-center gap-16">
                                {/* Elaboró */}
                                <div className="flex flex-col items-center w-56">
                                    <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                                    <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                                        {responsableElabora
                                            ? responsableElabora.nombre_completo || responsableElabora.nombre_manual
                                            : pp.elaborado_por || 'Nombre y Cargo'}
                                    </p>
                                    {(responsableElabora?.cargo || responsableElabora?.cargo_manual) && (
                                        <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                                            {responsableElabora.cargo || responsableElabora.cargo_manual}
                                        </p>
                                    )}
                                    <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Elaboró</p>
                                </div>

                                {/* Aprobó */}
                                <div className="flex flex-col items-center w-56">
                                    <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                                    <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                                        {responsableAprueba
                                            ? responsableAprueba.nombre_completo || responsableAprueba.nombre_manual
                                            : 'Nombre y Cargo'}
                                    </p>
                                    {(responsableAprueba?.cargo || responsableAprueba?.cargo_manual) && (
                                        <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                                            {responsableAprueba.cargo || responsableAprueba.cargo_manual}
                                        </p>
                                    )}
                                    <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Aprobó</p>
                                </div>
                            </div>
                        </div>

                        {/* Pie de página normativo */}
                        <div className="mt-8 pt-4 border-t border-gray-300 text-center">
                            <p className="text-[8px] text-gray-500">
                                Documento válido conforme al Decreto 111 de 1996 - Estatuto Orgánico del Presupuesto (Arts. 86-90)
                            </p>
                            <p className="text-[8px] text-gray-500 mt-1">
                                Sistema de Gestión Presupuestal - GESPRECON
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default DetallePPModal
