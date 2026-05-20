/**
 * Modal para aprobar presupuesto con confirmación
 *
 * Funcionalidades:
 * - Muestra resumen del presupuesto a aprobar
 * - Solicita observaciones opcionales
 * - Alerta sobre el bloqueo de edición post-aprobación
 * - Confirmación con loading state
 */

import { useState, useEffect, useCallback } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { AlertCircle, Lock, Scale } from 'lucide-react'
import type { TipoPresupuesto } from '../../shared/types/aprobaciones.types'
import { AprobacionesPresupuestalesService } from '../services/aprobacionesService'
import { logger } from '@/utils/logger'

// Tipos para las respuestas de servicios
interface BalanceData {
  balanceado: boolean
  total_ingresos: number
  total_gastos: number
  diferencia: number
  ingreso_aprobado: boolean
  gasto_aprobado: boolean
  puede_ejecutar: boolean
  vigencia: number
  mensaje: string
}

interface CamposContablesData {
  valido: boolean
  total_rubros: number
  rubros_validos: number
  rubros_invalidos: number
  rubros_con_errores: Array<{
    id: number
    codigo: string
    nombre: string
    campos_faltantes: string[]
  }>
}

interface AprobarPresupuestoModalProps {
  /** Controla si el modal está abierto */
  isOpen: boolean
  /** Función para cerrar el modal */
  onClose: () => void
  /** Función a ejecutar al confirmar aprobación */
  onConfirm: (observaciones: string) => void
  /** Tipo de presupuesto (INGRESO, GASTO o GENERAL) */
  tipoPresupuesto: TipoPresupuesto | 'GENERAL'
  /** Vigencia fiscal */
  vigencia: number
  /** Total de rubros en el presupuesto */
  totalRubros: number
  /** Total de rubros de ingresos (solo para modo GENERAL) */
  totalRubrosIngresos?: number
  /** Total de rubros de gastos (solo para modo GENERAL) */
  totalRubrosGastos?: number
  /** Estado de carga durante la aprobación */
  isLoading: boolean
}

export function AprobarPresupuestoModal({
  isOpen,
  onClose,
  onConfirm,
  tipoPresupuesto,
  vigencia,
  totalRubros,
  totalRubrosIngresos,
  totalRubrosGastos,
  isLoading
}: AprobarPresupuestoModalProps) {
  const [observaciones, setObservaciones] = useState('')
  const [balance, setBalance] = useState<BalanceData | null>(null)
  const [validacionContableIngresos, setValidacionContableIngresos] = useState<CamposContablesData | null>(null)
  const [validacionContableGastos, setValidacionContableGastos] = useState<CamposContablesData | null>(null)
  const [loadingBalance, setLoadingBalance] = useState(false)
  const [loadingValidacion, setLoadingValidacion] = useState(false)
  
  const esAprobacionGeneral = tipoPresupuesto === 'GENERAL'

  // Consultar balance y validación contable al abrir modal
  useEffect(() => {
    if (isOpen) {
      // Consultar balance
      setLoadingBalance(true)
      AprobacionesPresupuestalesService.consultarBalance(vigencia)
        .then(setBalance)
        .catch((error) => {
          logger.error('Error consultando balance:', error)
          setBalance(null)
        })
        .finally(() => setLoadingBalance(false))

      // Consultar validación de campos contables
      setLoadingValidacion(true)
      
      if (esAprobacionGeneral) {
        // Consultar ambos presupuestos
        Promise.all([
          AprobacionesPresupuestalesService.validarCamposContables('INGRESO', vigencia),
          AprobacionesPresupuestalesService.validarCamposContables('GASTO', vigencia)
        ])
          .then(([validacionIngresos, validacionGastos]) => {
            setValidacionContableIngresos(validacionIngresos)
            setValidacionContableGastos(validacionGastos)
          })
          .catch((error) => {
            logger.error('Error validando campos contables:', error)
            setValidacionContableIngresos(null)
            setValidacionContableGastos(null)
          })
          .finally(() => setLoadingValidacion(false))
      } else {
        // Consultar un solo presupuesto (modo legacy)
        AprobacionesPresupuestalesService.validarCamposContables(tipoPresupuesto as TipoPresupuesto, vigencia)
          .then((validacion) => {
            if (tipoPresupuesto === 'INGRESO') {
              setValidacionContableIngresos(validacion)
            } else {
              setValidacionContableGastos(validacion)
            }
          })
          .catch((error) => {
            logger.error('Error validando campos contables:', error)
            setValidacionContableIngresos(null)
            setValidacionContableGastos(null)
          })
          .finally(() => setLoadingValidacion(false))
      }
    }
  }, [isOpen, vigencia, tipoPresupuesto, esAprobacionGeneral])

  const handleSubmit = useCallback(() => {
    onConfirm(observaciones)
    setObservaciones('') // Limpiar después de enviar
  }, [onConfirm, observaciones])

  const handleClose = useCallback(() => {
    if (!isLoading) {
      setObservaciones('')
      onClose()
    }
  }, [isLoading, onClose])

  // Determinar texto según tipo de presupuesto
  const tipoTexto = esAprobacionGeneral 
    ? 'General (Ingresos y Gastos)' 
    : tipoPresupuesto === 'INGRESO' ? 'Ingresos' : 'Gastos'
  const tipoColor = tipoPresupuesto === 'INGRESO' ? 'green' : 'red'
  
  // Validación combinada para modo GENERAL
  const validacionTotal = esAprobacionGeneral && validacionContableIngresos && validacionContableGastos
    ? {
        valido: validacionContableIngresos.valido && validacionContableGastos.valido,
        total_rubros: validacionContableIngresos.total_rubros + validacionContableGastos.total_rubros,
        rubros_validos: validacionContableIngresos.rubros_validos + validacionContableGastos.rubros_validos,
        rubros_invalidos: validacionContableIngresos.rubros_invalidos + validacionContableGastos.rubros_invalidos,
        rubros_con_errores: [
          ...validacionContableIngresos.rubros_con_errores,
          ...validacionContableGastos.rubros_con_errores
        ]
      }
    : tipoPresupuesto === 'INGRESO' 
      ? validacionContableIngresos 
      : validacionContableGastos

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Lock className="h-5 w-5 text-pres-text-secondary" />
            Aprobar Presupuesto de {tipoTexto}
          </DialogTitle>
          <DialogDescription>
            Esta acción bloqueará el presupuesto inicial para modificaciones
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Alert de advertencia */}
          <Alert className="border-amber-200 dark:border-amber-700 bg-amber-50 dark:bg-amber-900/30">
            <AlertCircle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            <AlertDescription className="text-sm text-amber-800 dark:text-amber-300">
              <strong className="font-semibold">Importante:</strong> Una vez aprobado, los
              valores de <strong>presupuesto inicial</strong> no podrán modificarse. Solo se
              permitirán <strong>adiciones y reducciones presupuestales</strong> mediante acto
              administrativo.
            </AlertDescription>
          </Alert>

          {/* Resumen del presupuesto */}
          <div className="bg-pres-bg-inset rounded-lg p-4 space-y-2.5">
            <h4 className="text-sm font-semibold text-pres-text mb-3">Resumen</h4>

            <div className="flex justify-between text-sm">
              <span className="text-pres-text-secondary">Vigencia fiscal:</span>
              <span className="font-semibold text-pres-text">{vigencia}</span>
            </div>

            <div className="flex justify-between text-sm">
              <span className="text-pres-text-secondary">Tipo de presupuesto:</span>
              <span
                className={`font-semibold ${
                  tipoColor === 'green' ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
                }`}
              >
                {tipoTexto}
              </span>
            </div>

            {esAprobacionGeneral ? (
              <>
                <div className="flex justify-between text-sm border-t border-pres-border pt-2">
                  <span className="text-pres-text-secondary">Rubros de Ingresos:</span>
                  <span className="font-semibold text-green-600 dark:text-green-400">{totalRubrosIngresos} rubros</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-pres-text-secondary">Rubros de Gastos:</span>
                  <span className="font-semibold text-red-600 dark:text-red-400">{totalRubrosGastos} rubros</span>
                </div>
                <div className="flex justify-between text-sm border-t border-pres-border pt-2">
                  <span className="text-pres-text-secondary">Total de rubros:</span>
                  <span className="font-bold text-pres-text">{totalRubros} rubros</span>
                </div>
              </>
            ) : (
              <div className="flex justify-between text-sm pt-2 border-t border-pres-border">
                <span className="text-pres-text-secondary">Total de rubros:</span>
                <span className="font-bold text-pres-text">{totalRubros} rubros</span>
              </div>
            )}
          </div>

          {/* Grid de 2 columnas para Balance y Validación */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Balance Presupuestal */}
            {!loadingBalance && balance && (
              <div className={`rounded-lg p-4 space-y-2.5 border ${
                balance.balanceado
                  ? 'bg-blue-50 dark:bg-blue-900/30 border-blue-200 dark:border-blue-700'
                  : 'bg-amber-50 dark:bg-amber-900/30 border-amber-200 dark:border-amber-700'
              }`}>
                <h4 className={`text-sm font-semibold mb-3 flex items-center gap-2 ${
                  balance.balanceado ? 'text-blue-900 dark:text-blue-200' : 'text-amber-900 dark:text-amber-200'
                }`}>
                  <Scale className={`h-4 w-4 ${
                    balance.balanceado ? 'text-blue-600 dark:text-blue-400' : 'text-amber-600 dark:text-amber-400'
                  }`} />
                  Balance Presupuestal
                </h4>

                <div className="flex justify-between text-sm">
                  <span className={balance.balanceado ? 'text-blue-600 dark:text-blue-400' : 'text-amber-600 dark:text-amber-400'}>
                    Total Ingresos:
                  </span>
                  <span className={`font-semibold ${
                    balance.balanceado ? 'text-blue-900 dark:text-blue-200' : 'text-amber-900 dark:text-amber-200'
                  }`}>
                    ${balance.total_ingresos.toLocaleString('es-CO')}
                  </span>
                </div>

                <div className="flex justify-between text-sm">
                  <span className={balance.balanceado ? 'text-blue-600 dark:text-blue-400' : 'text-amber-600 dark:text-amber-400'}>
                    Total Gastos:
                  </span>
                  <span className={`font-semibold ${
                    balance.balanceado ? 'text-blue-900 dark:text-blue-200' : 'text-amber-900 dark:text-amber-200'
                  }`}>
                    ${balance.total_gastos.toLocaleString('es-CO')}
                  </span>
                </div>

                <div className={`flex justify-between text-sm pt-2 border-t ${
                  balance.balanceado ? 'border-blue-200 dark:border-blue-700' : 'border-amber-200 dark:border-amber-700'
                }`}>
                  <span className={balance.balanceado ? 'text-blue-600 dark:text-blue-400' : 'text-amber-600 dark:text-amber-400'}>
                    Diferencia:
                  </span>
                  <span className={`font-bold ${
                    balance.balanceado ? 'text-green-900 dark:text-green-300' : 'text-amber-900 dark:text-amber-200'
                  }`}>
                    ${balance.diferencia.toLocaleString('es-CO')}
                    {balance.balanceado ? ' ✅' : ' ⚠️'}
                  </span>
                </div>

                {!balance.balanceado && (
                  <Alert className="border-amber-200 dark:border-amber-700 bg-amber-50 dark:bg-amber-900/30 mt-2">
                    <AlertCircle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                    <AlertDescription className="text-xs text-amber-800 dark:text-amber-300">
                      El presupuesto no está balanceado.
                    </AlertDescription>
                  </Alert>
                )}
              </div>
            )}

            {/* Validación de Campos Contables */}
            {!loadingValidacion && validacionTotal && (
              <div className={`rounded-lg p-4 space-y-2.5 border ${
                validacionTotal.valido
                  ? 'bg-green-50 dark:bg-green-900/30 border-green-200 dark:border-green-700'
                  : 'bg-red-50 dark:bg-red-900/30 border-red-200 dark:border-red-700'
              }`}>
                <h4 className={`text-sm font-semibold mb-3 flex items-center gap-2 ${
                  validacionTotal.valido ? 'text-green-900 dark:text-green-200' : 'text-red-900 dark:text-red-200'
                }`}>
                  <AlertCircle className={`h-4 w-4 ${
                    validacionTotal.valido ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
                  }`} />
                  Campos Contables
                </h4>

                <div className="flex justify-between text-sm">
                  <span className={validacionTotal.valido ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}>
                    Rubros validados:
                  </span>
                  <span className={`font-semibold ${
                    validacionTotal.valido ? 'text-green-900 dark:text-green-200' : 'text-red-900 dark:text-red-200'
                  }`}>
                    {validacionTotal.rubros_validos} / {validacionTotal.total_rubros}
                  </span>
                </div>

                {validacionTotal.valido ? (
                  <div className="flex items-center gap-2 text-sm text-green-700 dark:text-green-300 mt-2">
                    <span className="text-lg">✅</span>
                    <span className="text-xs">Todos completos</span>
                  </div>
                ) : (
                  <Alert className="border-red-200 dark:border-red-700 bg-red-50 dark:bg-red-900/30 mt-2">
                    <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
                    <AlertDescription className="text-xs text-red-800 dark:text-red-300">
                      <strong>{validacionTotal.rubros_invalidos}</strong> rubros sin campos completos.
                    </AlertDescription>
                  </Alert>
                )}
              </div>
            )}
          </div>

          {/* Lista de rubros con errores (si hay) */}
          {validacionTotal && !validacionTotal.valido && validacionTotal.rubros_con_errores.length > 0 && (
            <div className="border border-red-200 dark:border-red-700 rounded-lg p-3 bg-red-50 dark:bg-red-900/30">
              <p className="text-xs font-medium text-red-700 dark:text-red-300 mb-2">
                Rubros con campos faltantes (mostrando {Math.min(validacionTotal.rubros_con_errores.length, 3)}):
              </p>
              <div className="space-y-1.5 max-h-28 overflow-y-auto">
                {validacionTotal.rubros_con_errores.slice(0, 3).map((rubro: CamposContablesData['rubros_con_errores'][0]) => (
                  <div key={rubro.id} className="text-xs text-red-600 dark:text-red-400 bg-pres-bg-card p-2 rounded border border-red-100 dark:border-red-800">
                    <div className="font-medium truncate">{rubro.codigo} - {rubro.nombre}</div>
                    <div className="text-red-500 dark:text-red-400">
                      Falta: {rubro.campos_faltantes.join(', ')}
                    </div>
                  </div>
                ))}
              </div>
              {validacionTotal.rubros_con_errores.length > 3 && (
                <p className="text-xs text-red-500 dark:text-red-400 italic mt-2">
                  ... y {validacionTotal.rubros_con_errores.length - 3} más
                </p>
              )}
            </div>
          )}

          {/* Campo de observaciones */}
          <div className="space-y-2">
            <Label htmlFor="observaciones" className="text-sm font-medium">
              Observaciones <span className="text-pres-text-muted font-normal">(opcional)</span>
            </Label>
            <Textarea
              id="observaciones"
              placeholder="Ej: Aprobado según Acuerdo Municipal 001-2025"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
              rows={3}
              disabled={isLoading}
              className="resize-none"
            />
            <p className="text-xs text-pres-text-muted">
              Las observaciones quedarán registradas en el sistema
            </p>
          </div>

          {/* Botones de acción */}
          <div className="flex justify-end gap-2 pt-2">
            <Button
              variant="outline"
              onClick={handleClose}
              disabled={isLoading}
              className="min-w-[100px]"
            >
              Cancelar
            </Button>
            <Button
              onClick={handleSubmit}
              disabled={
                isLoading || 
                totalRubros === 0
              }
              className="min-w-[140px]"
            >
              {isLoading ? (
                <>
                  <span className="animate-spin mr-2">⏳</span>
                  Aprobando...
                </>
              ) : (
                <>
                  <Lock className="h-4 w-4 mr-2" />
                  Confirmar Aprobación
                </>
              )}
            </Button>
          </div>

          {/* Mensaje si no hay rubros */}
          {totalRubros === 0 && (
            <Alert className="border-red-200 dark:border-red-700 bg-red-50 dark:bg-red-900/30">
              <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
              <AlertDescription className="text-sm text-red-800 dark:text-red-300">
                No se puede aprobar un presupuesto sin rubros. Agregue rubros primero.
              </AlertDescription>
            </Alert>
          )}

          {/* Mensaje si hay campos contables incompletos */}
          {validacionTotal && !validacionTotal.valido && (
            <Alert className="border-red-200 dark:border-red-700 bg-red-50 dark:bg-red-900/30">
              <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
              <AlertDescription className="text-sm text-red-800 dark:text-red-300">
                Complete los campos contables (contabilidad_1, contabilidad_2, contraloría) de todos los rubros tipo C antes de aprobar.
              </AlertDescription>
            </Alert>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}
