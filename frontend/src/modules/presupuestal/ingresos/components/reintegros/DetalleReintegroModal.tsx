/**
 * Modal de detalle de un reintegro de ingreso
 */
import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import {
  EstadoReintegroColors,
  MotivoReintegroLabels,
  MedioPagoReintegroLabels,
  type ReintegroIngresoDetalle,
  type MedioPagoReintegro,
} from '../../types/reintegro.types'
import { formatearMoneda, formatearFecha } from '@/lib/utils/formatters'

interface DetalleReintegroModalProps {
  open: boolean
  onClose: () => void
  reintegro: ReintegroIngresoDetalle | null
  loading?: boolean
}

const InfoRow: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className="flex justify-between py-1">
    <span className="text-sm text-muted-foreground">{label}</span>
    <span className="text-sm font-medium text-right max-w-[60%]">{children}</span>
  </div>
)

export const DetalleReintegroModal: React.FC<DetalleReintegroModalProps> = ({
  open,
  onClose,
  reintegro,
  loading = false,
}) => {
  if (!reintegro) return null

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[650px] max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-3">
            <span>Reintegro {reintegro.numero_reintegro}</span>
            <Badge className={EstadoReintegroColors[reintegro.estado]}>
              {reintegro.estado_display}
            </Badge>
          </DialogTitle>
        </DialogHeader>

        {loading ? (
          <div className="py-8 text-center text-muted-foreground">Cargando detalle...</div>
        ) : (
          <div className="space-y-4">
            {/* Información general */}
            <div>
              <h4 className="text-sm font-semibold mb-2">Información General</h4>
              <div className="space-y-1 rounded-md border p-3">
                <InfoRow label="Número:">{reintegro.numero_reintegro}</InfoRow>
                <InfoRow label="Fecha solicitud:">{formatearFecha(reintegro.fecha_solicitud)}</InfoRow>
                <InfoRow label="Vigencia:">{reintegro.vigencia_anio}</InfoRow>
                <InfoRow label="Motivo:">
                  {MotivoReintegroLabels[reintegro.motivo]}
                </InfoRow>
                <InfoRow label="Valor:">
                  <span className="text-base font-bold">
                    {formatearMoneda(Number(reintegro.valor_reintegro))}
                  </span>
                </InfoRow>
              </div>
            </div>

            <Separator />

            {/* Recaudo original */}
            <div>
              <h4 className="text-sm font-semibold mb-2">Recaudo Original</h4>
              <div className="space-y-1 rounded-md border p-3">
                <InfoRow label="Número recaudo:">{reintegro.recaudo_numero}</InfoRow>
                <InfoRow label="Valor recaudado:">
                  {formatearMoneda(Number(reintegro.recaudo_valor))}
                </InfoRow>
                <InfoRow label="Rubro:">{reintegro.rubro_codigo} - {reintegro.rubro_nombre}</InfoRow>
              </div>
            </div>

            <Separator />

            {/* Beneficiario */}
            <div>
              <h4 className="text-sm font-semibold mb-2">Beneficiario</h4>
              <div className="space-y-1 rounded-md border p-3">
                <InfoRow label="Nombre:">{reintegro.beneficiario_nombre}</InfoRow>
                <InfoRow label="NIT/CC:">{reintegro.beneficiario_nit}</InfoRow>
                {reintegro.beneficiario_direccion && (
                  <InfoRow label="Dirección:">{reintegro.beneficiario_direccion}</InfoRow>
                )}
                {reintegro.beneficiario_telefono && (
                  <InfoRow label="Teléfono:">{reintegro.beneficiario_telefono}</InfoRow>
                )}
              </div>
            </div>

            <Separator />

            {/* Justificación */}
            <div>
              <h4 className="text-sm font-semibold mb-2">Justificación</h4>
              <p className="text-sm p-3 rounded-md bg-muted/50">{reintegro.justificacion}</p>
            </div>

            {/* Aprobación */}
            {reintegro.fecha_aprobacion && (
              <>
                <Separator />
                <div>
                  <h4 className="text-sm font-semibold mb-2">Aprobación</h4>
                  <div className="space-y-1 rounded-md border p-3">
                    <InfoRow label="Fecha aprobación:">{formatearFecha(reintegro.fecha_aprobacion)}</InfoRow>
                    <InfoRow label="Acto:">{reintegro.numero_acto_aprobacion}</InfoRow>
                    <InfoRow label="Aprobado por:">{reintegro.aprobado_por_nombre}</InfoRow>
                  </div>
                </div>
              </>
            )}

            {/* Pago */}
            {reintegro.fecha_pago && (
              <>
                <Separator />
                <div>
                  <h4 className="text-sm font-semibold mb-2">Pago</h4>
                  <div className="space-y-1 rounded-md border p-3">
                    <InfoRow label="Fecha pago:">{formatearFecha(reintegro.fecha_pago)}</InfoRow>
                    <InfoRow label="Medio de pago:">
                      {reintegro.medio_pago
                        ? MedioPagoReintegroLabels[reintegro.medio_pago as MedioPagoReintegro]
                        : '-'}
                    </InfoRow>
                    <InfoRow label="Comprobante:">{reintegro.numero_comprobante_pago}</InfoRow>
                  </div>
                </div>
              </>
            )}

            {/* Observaciones */}
            {reintegro.observaciones && (
              <>
                <Separator />
                <div>
                  <h4 className="text-sm font-semibold mb-2">Observaciones</h4>
                  <p className="text-sm p-3 rounded-md bg-muted/50 whitespace-pre-line">
                    {reintegro.observaciones}
                  </p>
                </div>
              </>
            )}

            {/* Auditoría */}
            <Separator />
            <div className="text-xs text-muted-foreground space-y-1">
              <div>Solicitado por: {reintegro.solicitado_por_nombre}</div>
              <div>Creado: {formatearFecha(reintegro.created_at)}</div>
              <div>Actualizado: {formatearFecha(reintegro.updated_at)}</div>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
