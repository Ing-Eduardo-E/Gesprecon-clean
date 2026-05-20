/**
 * Componente para mostrar detalles completos de una Obligación Presupuestal
 * - Vista detallada con toda la información
 * - RP origen y beneficiario
 * - Documento soporte
 * - Historial de cambios de estado
 * - Cronograma de pagos heredado
 * - Incluye botón cerrar (X) y botón imprimir
 */
import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  X,
  FileText,
  User,
  Clock,
  AlertCircle,
  Calendar,
  ChevronDown,
  ChevronUp,
  Printer
} from 'lucide-react'
import { cn, gespreconTheme } from '@/lib/theme'
import { ImpactoContable } from '@/components/shared/impacto-contable'
import type { ObligacionPresupuestal } from '../types/op.types'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import { useCronogramaOP } from '../hooks/useCronogramaOP'
import { TablaCronogramaOP } from './TablaCronogramaOP'
import { ResumenCronogramaOP } from './ResumenCronogramaOP'
import VistaPreviewOP from './VistaPreviewOP'

interface DetalleOPProps {
  op: ObligacionPresupuestal
  onBack: () => void
}

export const DetalleOP: React.FC<DetalleOPProps> = ({ op, onBack }) => {
  // Estado para expandir/colapsar secciones
  const [cronogramaExpandido, setCronogramaExpandido] = React.useState(true)

  // Estado para mostrar modal de vista previa de impresión
  const [mostrarVistaPrevia, setMostrarVistaPrevia] = React.useState(false)

  // Hook para cronograma heredado
  const {
    cuotas,
    resumen,
    isLoading: isLoadingCronograma,
    tieneCronograma,
    marcarCuotaPagada
  } = useCronogramaOP(op.id)

  // Función helper para formatear fechas
  const formatFecha = (fecha?: string) => {
    if (!fecha) return 'N/A'
    try {
      return format(new Date(fecha), 'dd/MM/yyyy', { locale: es })
    } catch {
      return fecha
    }
  }

  // Función para obtener el color del badge según el estado
  const getEstadoBadge = (estado: string) => {
    const colores = {
      'ELABORADA': 'bg-blue-100 dark:bg-blue-900/40 text-blue-800 dark:text-blue-300',
      'CAUSADA': 'bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300',
      'PAGADA': 'bg-purple-100 dark:bg-purple-900/40 text-purple-800 dark:text-purple-300',
      'ANULADA': 'bg-red-100 dark:bg-red-900/40 text-red-800 dark:text-red-300',
    }
    return colores[estado as keyof typeof colores] || 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-200'
  }

  // Handler para marcar cuota como pagada
  const handleMarcarPagada = (cuotaId: number) => {
    marcarCuotaPagada({ cuotaId })
  }

  return (
    <div className="space-y-6 transition-colors">
      {/* Header con botón cerrar */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-full bg-red-500/20 flex items-center justify-center">
                <FileText className="w-5 h-5 text-red-400" />
              </div>
              <div>
                <CardTitle className={cn(gespreconTheme.text.title, "text-xl")}>
                  Detalle de Obligación Presupuestal
                </CardTitle>
                <p className="text-sm text-pres-text-muted">{op.numero_op}</p>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setMostrarVistaPrevia(true)}
                className="gap-2"
              >
                <Printer className="h-4 w-4" />
                Imprimir
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={onBack}
                className="h-8 w-8 p-0"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* Estado y Acciones Rápidas */}
      <Card className="gesprecon-card-transparent border-0">
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <span className="text-sm font-medium text-pres-text-secondary">Estado:</span>
              <Badge className={cn("text-sm", getEstadoBadge(op.estado))}>
                {op.estado}
              </Badge>
              {tieneCronograma && (
                <Badge className="bg-indigo-100 dark:bg-indigo-900/40 text-indigo-800 dark:text-indigo-300">
                  <Calendar className="w-3 h-3 mr-1" />
                  Con Cronograma
                </Badge>
              )}
            </div>
            <div className="flex items-center space-x-2">
              {op.puede_causarse && (
                <Badge className="bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300">
                  Puede Causarse
                </Badge>
              )}
              {op.puede_anularse && (
                <Badge className="bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-300">
                  Puede Anularse
                </Badge>
              )}
              {op.puede_editarse && (
                <Badge className="bg-blue-100 dark:bg-blue-900/40 text-blue-800 dark:text-blue-300">
                  Puede Editarse
                </Badge>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Cronograma de Pagos Heredado */}
      {(tieneCronograma || isLoadingCronograma) && (
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg flex items-center space-x-2">
                <Calendar className="w-5 h-5 text-indigo-500" />
                <span>Cronograma de Pagos Heredado</span>
                {tieneCronograma && (
                  <Badge variant="outline" className="ml-2">
                    {cuotas.length} cuota{cuotas.length !== 1 ? 's' : ''}
                  </Badge>
                )}
              </CardTitle>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setCronogramaExpandido(!cronogramaExpandido)}
                className="h-8 w-8 p-0"
              >
                {cronogramaExpandido ? (
                  <ChevronUp className="h-4 w-4" />
                ) : (
                  <ChevronDown className="h-4 w-4" />
                )}
              </Button>
            </div>
          </CardHeader>
          {cronogramaExpandido && (
            <CardContent className="space-y-6">
              {/* Resumen del Cronograma */}
              <ResumenCronogramaOP
                resumen={resumen}
                loading={isLoadingCronograma}
              />

              {/* Tabla de Cuotas */}
              <div>
                <h4 className="text-sm font-medium text-pres-text-secondary mb-3">
                  Detalle de Cuotas
                </h4>
                <TablaCronogramaOP
                  cuotas={cuotas}
                  loading={isLoadingCronograma}
                  showActions={op.estado !== 'ANULADA' && op.estado !== 'PAGADA'}
                  onMarcarPagada={handleMarcarPagada}
                />
              </div>
            </CardContent>
          )}
        </Card>
      )}

      {/* Información General */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg flex items-center space-x-2">
            <FileText className="w-5 h-5" />
            <span>Información General</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">Número OP:</span>
              <p className="text-pres-text">{op.numero_op}</p>
            </div>
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">Vigencia Fiscal:</span>
              <p className="text-pres-text">{op.vigencia_fiscal}</p>
            </div>
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">RP Origen:</span>
              <p className="font-medium text-blue-600">{op.numero_rp}</p>
            </div>
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">Valor Total:</span>
              <p className="text-pres-text font-bold text-lg">
                ${op.valor_total.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Beneficiario */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg flex items-center space-x-2">
            <User className="w-5 h-5" />
            <span>Beneficiario</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">Nombre:</span>
              <p className="text-pres-text">{op.beneficiario_nombre}</p>
            </div>
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">NIT:</span>
              <p className="text-pres-text">{op.beneficiario_nit}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Objeto de la Obligación */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg">Objeto de la Obligación</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-pres-text whitespace-pre-wrap">{op.objeto_obligacion}</p>
        </CardContent>
      </Card>

      {/* Fechas y Responsables */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg flex items-center space-x-2">
            <Clock className="w-5 h-5" />
            <span>Fechas y Responsables</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">Fecha Elaboración:</span>
              <p className="text-pres-text">{formatFecha(op.fecha_elaboracion)}</p>
            </div>
            <div>
              <span className="text-sm font-medium text-pres-text-secondary">Elaborado Por:</span>
              <p className="text-pres-text">{op.elaborado_por}</p>
            </div>
            {op.fecha_causacion && (
              <>
                <div>
                  <span className="text-sm font-medium text-pres-text-secondary">Fecha Causación:</span>
                  <p className="text-pres-text">{formatFecha(op.fecha_causacion)}</p>
                </div>
                <div>
                  <span className="text-sm font-medium text-pres-text-secondary">Causado Por:</span>
                  <p className="text-pres-text">{op.causado_por || 'N/A'}</p>
                </div>
              </>
            )}
            {op.fecha_pago && (
              <div>
                <span className="text-sm font-medium text-pres-text-secondary">Fecha Pago:</span>
                <p className="text-pres-text">{formatFecha(op.fecha_pago)}</p>
              </div>
            )}
            {op.fecha_anulacion && (
              <div>
                <span className="text-sm font-medium text-pres-text-secondary">Fecha Anulación:</span>
                <p className="text-pres-text">{formatFecha(op.fecha_anulacion)}</p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Motivo de Anulación (si aplica) */}
      {op.motivo_anulacion && (
        <Card className="bg-red-50 dark:bg-red-950/30 border-red-200 dark:border-red-800 transition-colors">
          <CardHeader>
            <CardTitle className="text-lg flex items-center space-x-2 text-red-800 dark:text-red-300">
              <AlertCircle className="w-5 h-5" />
              <span>Motivo de Anulación</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-red-900 dark:text-red-200 whitespace-pre-wrap">{op.motivo_anulacion}</p>
          </CardContent>
        </Card>
      )}

      {/* Observaciones */}
      {op.observaciones && (
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <CardTitle className="text-lg">Observaciones</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-pres-text whitespace-pre-wrap">{op.observaciones}</p>
          </CardContent>
        </Card>
      )}

      {/* Impacto Contable */}
      <ImpactoContable
        referenciaModulo="PRESUPUESTO_OP"
        referenciaId={op.id}
        titulo="Impacto Contable — Causación"
      />

      {/* Auditoría */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg">Auditoría</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div>
              <span className="font-medium text-pres-text-secondary">Creado:</span>
              <p className="text-pres-text">{formatFecha(op.created_at)}</p>
            </div>
            <div>
              <span className="font-medium text-pres-text-secondary">Creado Por:</span>
              <p className="text-pres-text">{op.created_by}</p>
            </div>
            <div>
              <span className="font-medium text-pres-text-secondary">Última Actualización:</span>
              <p className="text-pres-text">{formatFecha(op.updated_at)}</p>
            </div>
            {op.updated_by && (
              <div>
                <span className="font-medium text-pres-text-secondary">Actualizado Por:</span>
                <p className="text-pres-text">{op.updated_by}</p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Botón volver */}
      <div className="flex justify-end">
        <Button onClick={onBack} variant="outline">
          <X className="w-4 h-4 mr-2" />
          Cerrar
        </Button>
      </div>

      {/* Modal de Vista Previa para Impresión */}
      {mostrarVistaPrevia && (
        <VistaPreviewOP
          op={op}
          onCerrar={() => setMostrarVistaPrevia(false)}
        />
      )}
    </div>
  )
}

export default DetalleOP

