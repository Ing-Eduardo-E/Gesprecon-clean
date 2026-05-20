/**
 * Componente de resumen presupuestal que muestra el equilibrio entre ingresos y gastos
 * Calcula automáticamente diferencias y porcentajes de equilibrio
 */

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { 
  TrendingUp, 
  TrendingDown, 
  Equal, 
  AlertTriangle, 
  CheckCircle,
  DollarSign,
  Calculator,
  RefreshCw
} from 'lucide-react'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { useResumenPresupuestal } from '../../../hooks/useResumenPresupuestal'

interface ResumenPresupuestalProps {
  className?: string
  onActualizar?: () => void
  vigencia?: number // Prop opcional para pasar vigencia
}

export function ResumenPresupuestal({ className = '', onActualizar, vigencia }: ResumenPresupuestalProps) {
  const {
    datos,
    cargando,
    error,
    actualizar,
    formatearValor,
    calcularEquilibrio
  } = useResumenPresupuestal(vigencia)

  const handleActualizar = () => {
    actualizar()
    onActualizar?.()
  }

  // Validar que haya vigencia antes de intentar cargar datos
  if (!vigencia && !cargando && !error) {
    return (
      <Card className={className}>
        <CardContent className="p-6">
          <Alert className="bg-amber-50 dark:bg-amber-900/30 border-amber-200 dark:border-amber-700">
            <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            <AlertDescription className="text-amber-800 dark:text-amber-300">
              No se ha seleccionado una vigencia fiscal. Selecciona una vigencia para ver el resumen presupuestal.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    )
  }

  if (cargando) {
    return (
      <Card className={className}>
        <CardContent className="p-6">
          <div className="flex items-center justify-center gap-2">
            <LoadingSpinner size="sm" />
            <span className="text-sm text-gray-600 dark:text-gray-400">Cargando resumen presupuestal...</span>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error || !datos) {
    return (
      <Card className={className}>
        <CardContent className="p-6">
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              {error || 'No se pudo cargar el resumen presupuestal'}
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    )
  }

  const equilibrio = calcularEquilibrio(datos)

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Header con botón de actualizar */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100">Resumen Presupuestal</h3>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={handleActualizar}
          disabled={cargando}
        >
          <RefreshCw className={`h-4 w-4 mr-2 ${cargando ? 'animate-spin' : ''}`} />
          Actualizar
        </Button>
      </div>

      {/* Tarjetas de ingresos y gastos */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Ingresos */}
        <Card className="border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/30">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-green-800 dark:text-green-300">
              <TrendingUp className="h-5 w-5" />
              Total Ingresos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="text-2xl font-bold text-green-900 dark:text-green-200">
                {formatearValor(datos.ingresos.total)}
              </div>
              <div className="flex items-center gap-2 text-sm text-green-700 dark:text-green-400">
                <Badge variant="secondary" className="bg-green-100 dark:bg-green-800/50 text-green-800 dark:text-green-300">
                  {datos.ingresos.cantidad} rubros
                </Badge>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Gastos */}
        <Card className="border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/30">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-red-800 dark:text-red-300">
              <TrendingDown className="h-5 w-5" />
              Total Gastos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="text-2xl font-bold text-red-900 dark:text-red-200">
                {formatearValor(datos.gastos.total)}
              </div>
              <div className="flex items-center gap-2 text-sm text-red-700 dark:text-red-400">
                <Badge variant="secondary" className="bg-red-100 dark:bg-red-800/50 text-red-800 dark:text-red-300">
                  {datos.gastos.cantidad} rubros
                </Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Estado del equilibrio presupuestal */}
      <Card className={`${
        equilibrio.estado === 'equilibrado' 
          ? 'border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/30' 
          : equilibrio.estado === 'superavit'
          ? 'border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/30'
          : 'border-orange-200 dark:border-orange-800 bg-orange-50 dark:bg-orange-900/30'
      }`}>
        <CardHeader className="pb-3">
          <CardTitle className={`flex items-center gap-2 ${
            equilibrio.estado === 'equilibrado' 
              ? 'text-blue-800 dark:text-blue-300' 
              : equilibrio.estado === 'superavit'
              ? 'text-green-800 dark:text-green-300'
              : 'text-orange-800 dark:text-orange-300'
          }`}>
            {equilibrio.estado === 'equilibrado' ? (
              <Equal className="h-5 w-5" />
            ) : equilibrio.estado === 'superavit' ? (
              <TrendingUp className="h-5 w-5" />
            ) : (
              <TrendingDown className="h-5 w-5" />
            )}
            Estado Presupuestal
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              {equilibrio.estado === 'equilibrado' ? (
                <CheckCircle className="h-5 w-5 text-blue-600 dark:text-blue-400" />
              ) : (
                <AlertTriangle className="h-5 w-5 text-orange-600 dark:text-orange-400" />
              )}
              <span className={`font-medium ${
                equilibrio.estado === 'equilibrado' 
                  ? 'text-blue-900 dark:text-blue-200' 
                  : equilibrio.estado === 'superavit'
                  ? 'text-green-900 dark:text-green-200'
                  : 'text-orange-900 dark:text-orange-200'
              }`}>
                {equilibrio.mensaje}
              </span>
            </div>

            {equilibrio.estado !== 'equilibrado' && (
              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600 dark:text-gray-400">Diferencia:</span>
                  <span className="font-mono text-sm font-medium">
                    {formatearValor(equilibrio.diferencia)}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600 dark:text-gray-400">Porcentaje:</span>
                  <span className="font-mono text-sm font-medium">
                    {equilibrio.porcentaje.toFixed(2)}%
                  </span>
                </div>
              </div>
            )}

            {/* Recomendaciones */}
            {equilibrio.estado !== 'equilibrado' && (
              <Alert className={`${
                equilibrio.estado === 'superavit' 
                  ? 'border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/30' 
                  : 'border-orange-200 dark:border-orange-800 bg-orange-50 dark:bg-orange-900/30'
              }`}>
                <DollarSign className="h-4 w-4" />
                <AlertDescription className="text-sm">
                  {equilibrio.estado === 'superavit' 
                    ? `Tienes un excedente de ${formatearValor(equilibrio.diferencia)}. Considera aumentar inversiones o crear reservas.`
                    : `Necesitas ajustar el presupuesto. Considera reducir gastos en ${formatearValor(equilibrio.diferencia)} o aumentar ingresos.`
                  }
                </AlertDescription>
              </Alert>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Balance disponible */}
      <Card className="border-gray-200 dark:border-slate-700">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-gray-800 dark:text-gray-200">
            <Calculator className="h-5 w-5" />
            Balance Disponible
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-gray-600 dark:text-gray-400">Ingresos disponibles:</span>
              <div className="font-mono font-medium">
                {formatearValor(datos.ingresos.disponible)}
              </div>
            </div>
            <div>
              <span className="text-gray-600 dark:text-gray-400">Gastos disponibles:</span>
              <div className="font-mono font-medium">
                {formatearValor(datos.gastos.disponible)}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default ResumenPresupuestal
