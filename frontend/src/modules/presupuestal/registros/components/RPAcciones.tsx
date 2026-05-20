/**
 * Componente para manejar las acciones de un RP
 * Ver detalles, editar, comprometer, anular, imprimir reporte
 */

import React, { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Eye,
  Edit,
  Trash2,
  CheckCircle,
  AlertTriangle,
  FileCheck,
  FileText,
  Loader2,
  Unlock,
  MoreVertical,
  Printer,
  Download,
  Copy,
  FileSignature
} from 'lucide-react'
import type { RP } from '../types/rp.types'
import { EstadoRP } from '../types/rp.types'

/** Tipo para los elementos del array rp.cdps devuelto por el backend */
interface RPCDPDetalle {
  cdp_numero: string
  cdp?: {
    fecha_expedicion?: string
  }
}
import { useExpedirRP, useAnularRP, useLiberarDiferencias } from '../hooks'
import { RPUtils } from '../utils'
import rpService from '../services/rpService'
import { toast } from 'sonner'
import VistaPreviewRP from './VistaPreviewRP'
import { CrearDesdeRPModal } from '@/modules/contratacion'
import { logger } from '@/utils/logger'

interface RPAccionesProps {
  rp: RP
  onEditar?: (rp: RP) => void
}

export const RPAcciones: React.FC<RPAccionesProps> = ({
  rp,
  onEditar
}) => {
  const [showAnularDialog, setShowAnularDialog] = useState(false)
  const [showLiberarDialog, setShowLiberarDialog] = useState(false)
  const [motivoAnulacion, setMotivoAnulacion] = useState('')
  const [showVistaPrevia, setShowVistaPrevia] = useState(false)
  const [showCrearContratoModal, setShowCrearContratoModal] = useState(false)
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false)

  const expedirMutation = useExpedirRP()
  const anularMutation = useAnularRP()
  const liberarDiferenciasMutation = useLiberarDiferencias()

  const handleExpedir = async () => {
    if (!RPUtils.puedeComprometer(rp)) return
    
    try {
      await expedirMutation.mutateAsync(rp.id)
    } catch (error) {
      logger.error('Error al expedir RP:', error)
    }
  }

  const handleAnular = async () => {
    if (!motivoAnulacion.trim()) return
    
    try {
      await anularMutation.mutateAsync({ 
        id: rp.id, 
        motivo: motivoAnulacion.trim() 
      })
      setShowAnularDialog(false)
      setMotivoAnulacion('')
    } catch (error) {
      logger.error('Error al anular RP:', error)
    }
  }

  const handleLiberarDiferencias = async () => {
    if (!RPUtils.puedeLiberarDiferencias(rp)) return
    
    try {
      await liberarDiferenciasMutation.mutateAsync(rp.id)
      setShowLiberarDialog(false)
    } catch (error) {
      logger.error('Error al liberar diferencias:', error)
    }
  }

  const handleGenerarReporte = async () => {
    setShowVistaPrevia(true)
  }

  const handleImprimirRP = () => {
    toast.info('Función de impresión en desarrollo')
  }

  const handleDescargarPDF = async () => {
    if (isDownloadingPdf) return

    setIsDownloadingPdf(true)
    try {
      await rpService.descargarPDF(rp.id)
      toast.success(`PDF de ${rp.numero_rp} descargado correctamente`)
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No fue posible descargar el PDF del RP'
      toast.error('Error al descargar PDF', { description: message })
    } finally {
      setIsDownloadingPdf(false)
    }
  }

  const handleCopiarNumero = () => {
    navigator.clipboard.writeText(rp.numero_rp)
    toast.success(`Número ${rp.numero_rp} copiado al portapapeles`)
  }

  const handleCrearContrato = () => {
    setShowCrearContratoModal(true)
  }

  const handleVerCronograma = () => {
    toast.info('Vista de cronograma en desarrollo')
  }

  const handleVerMovimientos = () => {
    toast.info('Vista de movimientos en desarrollo')
  }

  // Determinar si se puede crear contrato desde este RP
  const puedeCrearContrato = () => {
    // Solo se puede crear contrato si el RP está expedido y no está anulado
    return rp.estado === EstadoRP.EXPEDIDO && !rp.anulado
  }

  const getEstadoColor = (estado: EstadoRP) => {
    const colores: Record<EstadoRP, string> = {
      [EstadoRP.BORRADOR]: 'bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300',
      [EstadoRP.EXPEDIDO]: 'bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-300',
      [EstadoRP.ANULADO]: 'bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-300',
      [EstadoRP.EJECUTADO]: 'bg-gray-100 dark:bg-gray-800/30 text-gray-800 dark:text-gray-300',
      [EstadoRP.PARCIALMENTE_EJECUTADO]: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-800 dark:text-yellow-300'
    }
    return colores[estado] || 'bg-gray-100 dark:bg-gray-800/30 text-gray-800 dark:text-gray-300'
  }

  return (
    <div className="flex items-center gap-2">
      {/* Ver detalles - Vista previa directa */}
      <Button 
        variant="ghost" 
        size="sm"
        title="Ver vista previa del RP"
        onClick={handleGenerarReporte}
        className="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300"
      >
        <Eye className="w-4 h-4" />
      </Button>

      {/* Modal de detalles (mantenido por si se necesita en el futuro) */}
      <Dialog>
        <DialogTrigger asChild>
          <Button 
            variant="ghost" 
            size="sm"
            title="Ver información detallada"
            className="text-pres-text-secondary hover:text-pres-text"
          >
            <FileText className="w-4 h-4" />
          </Button>
        </DialogTrigger>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto bg-pres-bg-card">
          <DialogHeader>
            <div className="flex items-center justify-between">
              <div>
                <DialogTitle className="flex items-center gap-2">
                  <FileCheck className="w-5 h-5 text-green-600 dark:text-green-400" />
                  {rp.numero_rp}
                </DialogTitle>
                <DialogDescription>
                  Detalles del Registro Presupuestal
                </DialogDescription>
              </div>
              <Badge className={getEstadoColor(rp.estado)}>
                {rp.estado}
              </Badge>
            </div>
          </DialogHeader>
          
          <div className="space-y-4">
            {/* Información Básica */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label className="text-sm font-medium text-pres-text-secondary">Vigencia Fiscal</Label>
                <p className="text-sm">{rp.vigencia_fiscal}</p>
              </div>
              <div>
                <Label className="text-sm font-medium text-pres-text-secondary">
                  {rp.fecha_expedicion ? 'Fecha Expedición' : 'Fecha Creación'}
                </Label>
                <p className="text-sm">
                  {rp.fecha_expedicion 
                    ? RPUtils.formatearFecha(rp.fecha_expedicion) 
                    : RPUtils.formatearFecha(rp.created_at)
                  }
                </p>
                {!rp.fecha_expedicion && (
                  <p className="text-xs text-pres-text-muted mt-1">
                    (RP en elaboración - sin fecha de expedición)
                  </p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label className="text-sm font-medium text-pres-text-secondary">Valor Contrato</Label>
                <p className="text-sm font-semibold text-green-600 dark:text-green-400">
                  {RPUtils.formatearValor(rp.valor_contrato)}
                </p>
              </div>
              <div>
                <Label className="text-sm font-medium text-pres-text-secondary">
                  {rp.cdps && rp.cdps.length > 1 ? 'Números CDP' : 'Número CDP'}
                </Label>
                <p className="text-sm font-semibold text-blue-600 dark:text-blue-400">
                  {rp.cdps && rp.cdps.length > 0 
                    ? rp.cdps.map((cdp: RPCDPDetalle) => cdp.cdp_numero).join(', ')
                    : 'No disponible'}
                </p>
              </div>
            </div>

            {rp.cdps && rp.cdps.length > 0 && rp.cdps[0].cdp?.fecha_expedicion && (
              <div>
                <Label className="text-sm font-medium text-pres-text-secondary">
                  Fecha Expedición CDP{rp.cdps.length > 1 ? 's' : ''}
                </Label>
                <p className="text-sm">
                  {rp.cdps.map((cdp: RPCDPDetalle) => (
                    cdp.cdp?.fecha_expedicion ? `CDP ${cdp.cdp_numero}: ${RPUtils.formatearFecha(cdp.cdp.fecha_expedicion)}` : null
                  )).filter(Boolean).join(' | ') || 'No disponible'}
                </p>
              </div>
            )}
            
            <div>
              <Label className="text-sm font-medium text-pres-text-secondary">Objeto Contractual</Label>
              <p className="text-sm bg-pres-bg-inset p-2 rounded text-justify text-pres-text">{rp.objeto_contractual}</p>
            </div>

            {/* Información del Beneficiario */}
            <div className="border-t border-pres-border pt-4">
              <h4 className="text-sm font-semibold text-pres-text mb-3">Información del Beneficiario</h4>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-sm font-medium text-pres-text-secondary">Nombre / Razón Social</Label>
                  <p className="text-sm">
                    {rp.beneficiario_nombre || 'No asignado'}
                  </p>
                </div>
                <div>
                  <Label className="text-sm font-medium text-pres-text-secondary">Identificación</Label>
                  <p className="text-sm">
                    {rp.beneficiario_documento || 'No disponible'}
                  </p>
              </div>
            </div>
            
            {/* Información de contacto del beneficiario - Campos opcionales pendientes de implementar */}
            {/* {(rp.beneficiario?.direccion_domicilio_principal || rp.beneficiario?.telefono_principal) && (
                <div className="grid grid-cols-2 gap-4 mt-3">
                  {rp.beneficiario?.direccion_domicilio_principal && (
                    <div>
                      <Label className="text-sm font-medium text-gray-600">Dirección</Label>
                      <p className="text-sm">{rp.beneficiario.direccion_domicilio_principal}</p>
                    </div>
                  )}
                  {rp.beneficiario?.telefono_principal && (
                    <div>
                      <Label className="text-sm font-medium text-gray-600">Teléfono</Label>
                      <p className="text-sm">{rp.beneficiario.telefono_principal}</p>
                    </div>
                  )}
                </div>
              )} */}
            </div>            {/* Información Contractual */}
            <div className="border-t border-pres-border pt-4">
              <h4 className="text-sm font-semibold text-pres-text mb-3">Información Contractual</h4>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-sm font-medium text-pres-text-secondary">Tipo de Contrato</Label>
                  <p className="text-sm">{rp.tipo_contrato}</p>
                </div>
                {rp.modalidad_seleccion && (
                  <div>
                    <Label className="text-sm font-medium text-pres-text-secondary">Modalidad de Selección</Label>
                    <p className="text-sm">{rp.modalidad_seleccion}</p>
                  </div>
                )}
              </div>

              {rp.numero_contrato && (
                <div className="mt-3">
                  <Label className="text-sm font-medium text-pres-text-secondary">Número de Contrato</Label>
                  <p className="text-sm">{rp.numero_contrato}</p>
                </div>
              )}

              {rp.plazo_ejecucion && (
                <div className="mt-3">
                  <Label className="text-sm font-medium text-pres-text-secondary">Plazo de Ejecución</Label>
                  <p className="text-sm">{rp.plazo_ejecucion} días</p>
                </div>
              )}
            </div>

            {/* Observaciones */}
            {rp.observaciones && (
              <div className="border-t border-pres-border pt-4">
                <Label className="text-sm font-medium text-pres-text-secondary">Observaciones</Label>
                <p className="text-sm bg-pres-bg-inset p-2 rounded mt-1 text-pres-text">{rp.observaciones}</p>
              </div>
            )}

            {/* Estado de Anulación */}
            {rp.anulado && rp.motivo_anulacion && (
              <div className="border-t border-pres-border pt-4">
                <div className="bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800/50 rounded p-3">
                  <Label className="text-sm font-medium text-red-600 dark:text-red-400">Motivo de Anulación</Label>
                  <p className="text-sm text-red-800 dark:text-red-300 mt-1">{rp.motivo_anulacion}</p>
                  {rp.fecha_anulacion && (
                    <p className="text-xs text-red-600 dark:text-red-400 mt-1">
                      Anulado el: {RPUtils.formatearFecha(rp.fecha_anulacion)}
                    </p>
                  )}
                </div>
              </div>
            )}

          </div>
        </DialogContent>
      </Dialog>


      {/* Editar RP */}
      {RPUtils.puedeEditar(rp) && (
        <Button 
          variant="ghost" 
          size="sm"
          title="Editar RP"
          onClick={() => onEditar?.(rp)}
        >
          <Edit className="w-4 h-4" />
        </Button>
      )}

      {/* Expedir RP */}
      {RPUtils.puedeComprometer(rp) && (
        <Button
          variant="ghost"
          size="sm"
          title="Expedir RP"
          onClick={handleExpedir}
          disabled={expedirMutation.isPending}
          className="text-green-600 hover:text-green-700 dark:text-green-400 dark:hover:text-green-300"
        >
          {expedirMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <CheckCircle className="w-4 h-4" />
          )}
        </Button>
      )}

      {/* Crear Contrato */}
      {puedeCrearContrato() && (
        <Button
          variant="ghost"
          size="sm"
          title="Crear proceso de contratación desde este RP"
          onClick={handleCrearContrato}
          className="text-purple-600 hover:text-purple-700 dark:text-purple-400 dark:hover:text-purple-300"
        >
          <FileSignature className="w-4 h-4" />
        </Button>
      )}

      {/* Liberar Diferencias */}
      {RPUtils.puedeLiberarDiferencias(rp) && (
        <Dialog open={showLiberarDialog} onOpenChange={setShowLiberarDialog}>
          <DialogTrigger asChild>
            <Button 
              variant="ghost" 
              size="sm" 
              className="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300"
              title="Liberar diferencias CDP vs Contrato"
            >
              <Unlock className="w-4 h-4" />
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <div className="flex items-center justify-between">
                <div>
                  <DialogTitle className="flex items-center gap-2 text-blue-600">
                    <Unlock className="w-5 h-5" />
                    Liberar Diferencias CDP vs Contrato
                  </DialogTitle>
                  <DialogDescription>
                    RP {rp.numero_rp}
                  </DialogDescription>
                </div>
              </div>
            </DialogHeader>
            
            <div className="space-y-4">
              <div className="bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800/50 rounded p-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium text-blue-700 dark:text-blue-300">Valor Total CDPs</Label>
                    <p className="text-lg font-semibold text-blue-900 dark:text-blue-100">
                      {RPUtils.formatearValor(rp.valor_total_cdps || 0)}
                    </p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium text-blue-700 dark:text-blue-300">Valor Contrato</Label>
                    <p className="text-lg font-semibold text-blue-900 dark:text-blue-100">
                      {RPUtils.formatearValor(rp.valor_contrato || 0)}
                    </p>
                  </div>
                </div>
                <div className="mt-3 pt-3 border-t border-blue-200 dark:border-blue-800/50">
                  <Label className="text-sm font-medium text-blue-700 dark:text-blue-300">Diferencia a Liberar</Label>
                  <p className="text-xl font-bold text-green-600 dark:text-green-400">
                    {RPUtils.formatearValor((rp.valor_total_cdps || 0) - (rp.valor_contrato || 0))}
                  </p>
                </div>
              </div>

              <div className="text-sm text-pres-text-secondary">
                <p>
                  Esta operación liberará la diferencia entre el valor de los CDPs y el valor del contrato,
                  distribuyéndola proporcionalmente entre los CDPs vinculados.
                </p>
                <p className="mt-2 font-medium text-pres-text">
                  Esta acción no se puede revertir.
                </p>
              </div>
              
              <div className="flex justify-end gap-3">
                <Button 
                  variant="outline" 
                  onClick={() => setShowLiberarDialog(false)}
                >
                  Cancelar
                </Button>
                <Button 
                  className="bg-blue-600 hover:bg-blue-700 dark:bg-blue-700 dark:hover:bg-blue-600"
                  onClick={handleLiberarDiferencias}
                  disabled={liberarDiferenciasMutation.isPending}
                >
                  {liberarDiferenciasMutation.isPending ? (
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                  ) : null}
                  Liberar Diferencias
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      )}

      {/* Anular RP */}
      {RPUtils.puedeAnular(rp) && (
        <Dialog open={showAnularDialog} onOpenChange={setShowAnularDialog}>
          <DialogTrigger asChild>
            <Button 
              variant="ghost" 
              size="sm" 
              className="text-red-600 hover:text-red-700"
              title="Anular RP"
            >
              <Trash2 className="w-4 h-4" />
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <div className="flex items-center justify-between">
                <div>
                  <DialogTitle className="flex items-center gap-2 text-red-600">
                    <AlertTriangle className="w-5 h-5" />
                    Anular Registro Presupuestal
                  </DialogTitle>
                  <DialogDescription>
                    ¿Está seguro de anular el RP {rp.numero_rp}?
                  </DialogDescription>
                </div>
              </div>
            </DialogHeader>
            
            <div className="space-y-4">
              <div>
                <Label htmlFor="motivo">Motivo de anulación *</Label>
                <Textarea
                  id="motivo"
                  placeholder="Ingrese el motivo de la anulación..."
                  value={motivoAnulacion}
                  onChange={(e) => setMotivoAnulacion(e.target.value)}
                  className="mt-1"
                  rows={3}
                />
              </div>
              
              <div className="flex justify-end gap-3">
                <Button 
                  variant="outline" 
                  onClick={() => setShowAnularDialog(false)}
                >
                  Cancelar
                </Button>
                <Button 
                  variant="destructive"
                  onClick={handleAnular}
                  disabled={!motivoAnulacion.trim() || anularMutation.isPending}
                >
                  {anularMutation.isPending ? (
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                  ) : null}
                  Anular RP
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      )}

      {/* Menú de Acciones Adicionales */}
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button 
            variant="ghost" 
            size="sm"
            className="h-8 w-8 p-0"
          >
            <MoreVertical className="h-4 w-4" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-56 bg-pres-bg-card border-pres-border">
          <DropdownMenuLabel>Acciones del RP</DropdownMenuLabel>
          <DropdownMenuSeparator />

          {puedeCrearContrato() && (
            <>
              <DropdownMenuItem onClick={handleCrearContrato}>
                <FileSignature className="mr-2 h-4 w-4" />
                Crear proceso de contratación
              </DropdownMenuItem>
              <DropdownMenuSeparator />
            </>
          )}

          <DropdownMenuItem onClick={handleCopiarNumero}>
            <Copy className="mr-2 h-4 w-4" />
            Copiar número de RP
          </DropdownMenuItem>

          <DropdownMenuItem onClick={handleVerCronograma} disabled>
            <FileText className="mr-2 h-4 w-4" />
            Ver cronograma de pagos
          </DropdownMenuItem>

          <DropdownMenuItem onClick={handleVerMovimientos} disabled>
            <FileCheck className="mr-2 h-4 w-4" />
            Ver movimientos
          </DropdownMenuItem>

          <DropdownMenuSeparator />

          <DropdownMenuItem onClick={handleImprimirRP} disabled>
            <Printer className="mr-2 h-4 w-4" />
            Imprimir RP
          </DropdownMenuItem>

          <DropdownMenuItem onClick={handleDescargarPDF} disabled={isDownloadingPdf}>
            {isDownloadingPdf ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Download className="mr-2 h-4 w-4" />
            )}
            {isDownloadingPdf ? 'Descargando PDF...' : 'Descargar PDF'}
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      {/* Vista Previa del RP */}
      {showVistaPrevia && (
        <VistaPreviewRP
          rp={rp}
          onCerrar={() => setShowVistaPrevia(false)}
        />
      )}

      {/* Modal Crear Contrato desde RP */}
      {showCrearContratoModal && (
        <CrearDesdeRPModal
          open={showCrearContratoModal}
          onOpenChange={setShowCrearContratoModal}
          rpId={rp.id}
          rpNumero={rp.numero_rp}
          rpObjeto={rp.objeto_contractual}
          rpValor={rp.valor_contrato}
        />
      )}
    </div>
  )
}

export default RPAcciones