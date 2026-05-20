/**
 * Component: ModalTransicionVigencia
 * Sistema GESPRECON - Frontend
 *
 * Modal de confirmación para cambiar entre vigencias
 * Muestra advertencias y cambios de permisos
 */

import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { ArrowRight, AlertTriangle, Info, CheckCircle2, XCircle } from 'lucide-react'
import type { Vigencia, EstadoVigencia } from '../types/vigencia.types'

// ============================================================================
// TYPES
// ============================================================================

interface ModalTransicionVigenciaProps {
  open: boolean
  onClose: () => void
  onConfirm: () => void
  vigenciaOrigen: Vigencia | null
  vigenciaDestino: Vigencia | null
}

// ============================================================================
// HELPERS
// ============================================================================

/**
 * Obtener badge de estado
 */
const getEstadoBadge = (estado: EstadoVigencia) => {
  switch (estado) {
    case 'ABIERTA':
      return <Badge variant="default" className="bg-green-200 text-green-900 border-green-300 dark:bg-green-900/40 dark:text-green-300 dark:border-green-700">Activa</Badge>
    case 'FUTURA':
      return <Badge variant="default">Futura</Badge>
    case 'CERRADA':
      return <Badge variant="secondary">Cerrada</Badge>
  }
}

/**
 * Obtener modo de operación
 */
const getModo = (estado: EstadoVigencia): string => {
  switch (estado) {
    case 'ABIERTA':
      return 'Modo Operación'
    case 'FUTURA':
      return 'Modo Planificación'
    case 'CERRADA':
      return 'Modo Consulta'
  }
}

/**
 * Obtener advertencias según transición
 */
const getAdvertencias = (desde: EstadoVigencia, hacia: EstadoVigencia): string[] => {
  const advertencias: string[] = []

  // De ABIERTA a otros estados
  if (desde === 'ABIERTA' && hacia === 'FUTURA') {
    advertencias.push('Cambiarás a modo PLANIFICACIÓN')
    advertencias.push('No podrás crear CDPs, RPs ni obligaciones reales')
    advertencias.push('Solo podrás trabajar en presupuestos futuros')
  }

  if (desde === 'ABIERTA' && hacia === 'CERRADA') {
    advertencias.push('Cambiarás a modo CONSULTA (solo lectura)')
    advertencias.push('No podrás realizar ninguna modificación')
    advertencias.push('Esta es una vigencia histórica cerrada')
  }

  // De FUTURA a otros estados
  if (desde === 'FUTURA' && hacia === 'ABIERTA') {
    advertencias.push('Volverás a modo OPERACIÓN activa')
    advertencias.push('Podrás crear CDPs, RPs y ejecutar presupuesto')
    advertencias.push('Trabajarás con la vigencia en ejecución actual')
  }

  if (desde === 'FUTURA' && hacia === 'CERRADA') {
    advertencias.push('Cambiarás a modo CONSULTA (solo lectura)')
    advertencias.push('No podrás realizar modificaciones')
    advertencias.push('Esta vigencia está cerrada')
  }

  // De CERRADA a otros estados
  if (desde === 'CERRADA' && hacia === 'ABIERTA') {
    advertencias.push('Saldrás del modo CONSULTA')
    advertencias.push('Volverás a tener permisos de OPERACIÓN')
    advertencias.push('Podrás ejecutar presupuesto y crear documentos')
  }

  if (desde === 'CERRADA' && hacia === 'FUTURA') {
    advertencias.push('Saldrás del modo CONSULTA')
    advertencias.push('Cambiarás a modo PLANIFICACIÓN')
    advertencias.push('Podrás trabajar en presupuestos futuros')
  }

  // Siempre agregar advertencia de recarga
  advertencias.push('Los datos del dashboard se actualizarán automáticamente')

  return advertencias
}

/**
 * Obtener permisos por estado
 */
const getPermisos = (estado: EstadoVigencia) => {
  switch (estado) {
    case 'ABIERTA':
      return [
        { permiso: 'Crear CDPs', permitido: true },
        { permiso: 'Crear RPs', permitido: true },
        { permiso: 'Registrar obligaciones', permitido: true },
        { permiso: 'Ejecutar pagos', permitido: true },
        { permiso: 'Modificar presupuesto', permitido: true },
        { permiso: 'Consultar información', permitido: true }
      ]
    case 'FUTURA':
      return [
        { permiso: 'Crear CDPs', permitido: false },
        { permiso: 'Crear RPs', permitido: false },
        { permiso: 'Registrar obligaciones', permitido: false },
        { permiso: 'Ejecutar pagos', permitido: false },
        { permiso: 'Planificar presupuesto', permitido: true },
        { permiso: 'Consultar información', permitido: true }
      ]
    case 'CERRADA':
      return [
        { permiso: 'Crear CDPs', permitido: false },
        { permiso: 'Crear RPs', permitido: false },
        { permiso: 'Registrar obligaciones', permitido: false },
        { permiso: 'Ejecutar pagos', permitido: false },
        { permiso: 'Modificar presupuesto', permitido: false },
        { permiso: 'Consultar información', permitido: true }
      ]
  }
}

// ============================================================================
// COMPONENT
// ============================================================================

export const ModalTransicionVigencia: React.FC<ModalTransicionVigenciaProps> = ({
  open,
  onClose,
  onConfirm,
  vigenciaOrigen,
  vigenciaDestino
}) => {
  if (!vigenciaOrigen || !vigenciaDestino) {
    return null
  }

  const advertencias = getAdvertencias(vigenciaOrigen.estado, vigenciaDestino.estado)
  const permisosDestino = getPermisos(vigenciaDestino.estado)

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-amber-500" />
            Confirmar cambio de vigencia
          </DialogTitle>
          <DialogDescription>
            Estás a punto de cambiar el contexto de trabajo. Revisa los cambios antes de continuar.
          </DialogDescription>
        </DialogHeader>

        {/* Transición visual */}
        <div className="flex items-center justify-center gap-4 py-4">
          {/* Vigencia origen */}
          <div className="flex flex-col items-center gap-2 p-4 border rounded-lg bg-gray-50 dark:bg-gray-900">
            <span className="text-sm text-gray-500">Vigencia actual</span>
            <div className="text-2xl font-bold">{vigenciaOrigen.anio}</div>
            {getEstadoBadge(vigenciaOrigen.estado)}
            <span className="text-xs text-gray-600">{getModo(vigenciaOrigen.estado)}</span>
          </div>

          {/* Flecha */}
          <ArrowRight className="h-8 w-8 text-gray-400" />

          {/* Vigencia destino */}
          <div className="flex flex-col items-center gap-2 p-4 border-2 border-primary rounded-lg bg-primary/5">
            <span className="text-sm text-gray-500">Nueva vigencia</span>
            <div className="text-2xl font-bold">{vigenciaDestino.anio}</div>
            {getEstadoBadge(vigenciaDestino.estado)}
            <span className="text-xs text-gray-600">{getModo(vigenciaDestino.estado)}</span>
          </div>
        </div>

        {/* Advertencias */}
        <Alert>
          <Info className="h-4 w-4" />
          <AlertDescription>
            <div className="space-y-2">
              <p className="font-semibold">Cambios importantes:</p>
              <ul className="list-disc list-inside space-y-1 text-sm">
                {advertencias.map((advertencia, index) => (
                  <li key={index}>{advertencia}</li>
                ))}
              </ul>
            </div>
          </AlertDescription>
        </Alert>

        {/* Tabla de permisos */}
        <div className="border rounded-lg overflow-hidden">
          <div className="bg-gray-100 dark:bg-gray-800 px-4 py-2 font-semibold text-sm">
            Permisos en vigencia {vigenciaDestino.anio}
          </div>
          <div className="divide-y">
            {permisosDestino.map((item, index) => (
              <div key={index} className="flex items-center justify-between px-4 py-2 text-sm">
                <span>{item.permiso}</span>
                {item.permitido ? (
                  <CheckCircle2 className="h-4 w-4 text-green-600" />
                ) : (
                  <XCircle className="h-4 w-4 text-gray-400" />
                )}
              </div>
            ))}
          </div>
        </div>

        <DialogFooter className="gap-2">
          <Button variant="outline" onClick={onClose}>
            Cancelar
          </Button>
          <Button onClick={onConfirm}>
            Cambiar contexto
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
