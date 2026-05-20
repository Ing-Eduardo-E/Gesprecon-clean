/**
 * Página principal para gestión de aprobaciones presupuestales
 * CUMPLE REGLAS CLAUDE.md: Embebible en DashboardLayout, <400 líneas, modular
 */

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Shield, ShieldCheck, Plus, X, BarChart3, AlertTriangle, CheckCircle } from 'lucide-react'

import FormularioAprobacion from '../../modificaciones/components/FormularioAprobacion'
import { TablaAprobaciones } from '../components'
import type { AprobacionPresupuestal } from '../../shared/types/aprobaciones.types'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useAprobaciones } from '../hooks/useAprobaciones'

type Vista = 'dashboard' | 'formulario' | 'detalle'

interface Props {
  onCerrar?: () => void
}

export default function AprobacionesPresupuestalesPage({ onCerrar }: Props) {
  const { vigenciaActual } = useVigenciaContext()
  const [vistaActual, setVistaActual] = useState<Vista>('dashboard')
  const [aprobacionSeleccionada, setAprobacionSeleccionada] = useState<AprobacionPresupuestal | null>(null)

  const {
    estadisticas,
    estaAprobado
  } = useAprobaciones(vigenciaActual?.anio ?? null)

  const handleFormularioCerrar = () => {
    setVistaActual('dashboard')
  }

  const handleSeleccionarAprobacion = (aprobacion: AprobacionPresupuestal) => {
    setAprobacionSeleccionada(aprobacion)
    setVistaActual('detalle')
  }

  if (vistaActual === 'formulario') {
    return <FormularioAprobacion onCerrar={handleFormularioCerrar} />
  }

  return (
    <div className="space-y-6 bg-pres-bg min-h-screen">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
            <Shield className="h-8 w-8 text-gesprecon-fog" />
            Aprobaciones Presupuestales
          </h1>
          <p className="text-gray-600 mt-1">
            Control de bloqueo y desbloqueo de presupuestos - Vigencia {vigenciaActual?.anio || 'No definida'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            onClick={() => setVistaActual('formulario')}
            className="flex items-center gap-2 bg-gesprecon-fog hover:bg-gesprecon-fog/90"
          >
            <Plus className="h-4 w-4" />
            Gestionar Aprobación
          </Button>
          {onCerrar && (
            <Button
              variant="outline"
              size="sm"
              onClick={onCerrar}
              className="gap-1"
            >
              <X className="h-4 w-4" />
              Cerrar
            </Button>
          )}
        </div>
      </div>

      {/* Dashboard de Estado Actual */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Estado Ingresos */}
        <Card className="border-green-200">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2 text-green-700">
              <ShieldCheck className="h-4 w-4" />
              Ingresos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className={`px-2 py-1 rounded text-xs font-medium ${vigenciaActual && estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio)
                  ? 'bg-green-100 text-green-800'
                  : 'bg-yellow-100 text-yellow-800'
                }`}>
                {vigenciaActual && estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio) ? (
                  <>
                    <CheckCircle className="h-3 w-3 inline mr-1" />
                    Aprobado
                  </>
                ) : (
                  <>
                    <AlertTriangle className="h-3 w-3 inline mr-1" />
                    Borrador
                  </>
                )}
              </div>
              <p className="text-xs text-gray-600">
                {vigenciaActual && estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio)
                  ? 'Bloqueado contra modificaciones'
                  : 'Permitidas las modificaciones'
                }
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Estado Gastos */}
        <Card className="border-red-200">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2 text-red-700">
              <Shield className="h-4 w-4" />
              Gastos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className={`px-2 py-1 rounded text-xs font-medium ${vigenciaActual && estaAprobado(TipoPresupuesto.GASTO, vigenciaActual.anio)
                  ? 'bg-green-100 text-green-800'
                  : 'bg-yellow-100 text-yellow-800'
                }`}>
                {vigenciaActual && estaAprobado(TipoPresupuesto.GASTO, vigenciaActual.anio) ? (
                  <>
                    <CheckCircle className="h-3 w-3 inline mr-1" />
                    Aprobado
                  </>
                ) : (
                  <>
                    <AlertTriangle className="h-3 w-3 inline mr-1" />
                    Borrador
                  </>
                )}
              </div>
              <p className="text-xs text-gray-600">
                {vigenciaActual && estaAprobado(TipoPresupuesto.GASTO, vigenciaActual.anio)
                  ? 'Bloqueado contra modificaciones'
                  : 'Permitidas las modificaciones'
                }
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Estadísticas Generales */}
        <Card className="border-blue-200">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2 text-blue-700">
              <BarChart3 className="h-4 w-4" />
              Total Aprobaciones
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="text-lg font-bold text-blue-800">
                {estadisticas?.total_aprobaciones || 0}
              </div>
              <p className="text-xs text-gray-600">
                Todas las vigencias
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Vigencia Actual */}
        <Card className="border-purple-200">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2 text-purple-700">
              <Shield className="h-4 w-4" />
              Vigencia Actual
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="text-lg font-bold text-purple-800">
                {vigenciaActual?.anio || 'No definida'}
              </div>
              <p className="text-xs text-gray-600">
                Vigencia fiscal activa
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Alertas de Estado */}
      <div className="space-y-3">
        {vigenciaActual && estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio) &&
          estaAprobado(TipoPresupuesto.GASTO, vigenciaActual.anio) && (
            <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
              <div className="flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-green-600" />
                <span className="text-sm font-medium text-green-800">
                  Presupuesto Completamente Aprobado
                </span>
              </div>
              <p className="text-xs text-green-700 mt-1">
                Tanto ingresos como gastos están aprobados y protegidos contra modificaciones no autorizadas.
              </p>
            </div>
          )}

        {vigenciaActual && (!estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio) ||
          !estaAprobado(TipoPresupuesto.GASTO, vigenciaActual.anio)) && (
            <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-yellow-600" />
                <span className="text-sm font-medium text-yellow-800">
                  Aprobación Pendiente
                </span>
              </div>
              <p className="text-xs text-yellow-700 mt-1">
                {!estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio) && !estaAprobado(TipoPresupuesto.GASTO, vigenciaActual.anio)
                  ? 'Ningún presupuesto está aprobado. Se permiten modificaciones.'
                  : `El presupuesto de ${!estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual.anio) ? 'ingresos' : 'gastos'} requiere aprobación.`
                }
              </p>
            </div>
          )}
      </div>

      {/* Tabla de Historial */}
      <TablaAprobaciones
        vigenciaActual={vigenciaActual?.anio ?? null}
        onSeleccionar={handleSeleccionarAprobacion}
      />

      {/* Modal de Detalle (si se implementa en el futuro) */}
      {vistaActual === 'detalle' && aprobacionSeleccionada && (
        <Card className="mt-4 border-blue-200">
          <CardHeader>
            <CardTitle className="text-sm">Detalle de Aprobación</CardTitle>
            <CardDescription className="text-xs">
              ID: {aprobacionSeleccionada.id} - {aprobacionSeleccionada.tipo_presupuesto}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 text-xs">
              <p><strong>Estado:</strong> {aprobacionSeleccionada.estado}</p>
              <p><strong>Vigencia:</strong> {aprobacionSeleccionada.vigencia_fiscal}</p>
              <p><strong>Fecha Creación:</strong> {new Date(aprobacionSeleccionada.fecha_creacion).toLocaleString('es-CO')}</p>
              {aprobacionSeleccionada.fecha_aprobacion && (
                <p><strong>Fecha Aprobación:</strong> {new Date(aprobacionSeleccionada.fecha_aprobacion).toLocaleString('es-CO')}</p>
              )}
              {aprobacionSeleccionada.observaciones && (
                <p><strong>Observaciones:</strong> {aprobacionSeleccionada.observaciones}</p>
              )}
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setVistaActual('dashboard')}
              className="mt-3"
            >
              Cerrar Detalle
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  )
}