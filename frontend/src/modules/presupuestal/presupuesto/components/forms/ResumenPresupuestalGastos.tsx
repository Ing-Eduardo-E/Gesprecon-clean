/**
 * Componente de resumen presupuestal para gastos
 * Extraído de FormularioPresupuestoGastos.tsx para cumplir regla de 400 líneas
 */

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Calculator,
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  Info,
  Eye
} from 'lucide-react'
import type { RubroPresupuestoGasto } from '../../types/presupuesto.types'

interface ResumenPresupuestalGastosProps {
  rubros: RubroPresupuestoGasto[]
}

export function ResumenPresupuestalGastos({ rubros }: ResumenPresupuestalGastosProps) {
  // Calcular totales solo para cuentas finales (tipo 'C')
  const rubrosTipoC = rubros.filter(r => r.tipo === 'C')
  const totalPresupuestoActual = rubrosTipoC.reduce((sum, r) => sum + r.presupuesto_actual, 0)
  const totalComprometido = rubrosTipoC.reduce((sum, r) => sum + r.valor_comprometido, 0)
  const totalCDPsElaborados = rubrosTipoC.reduce((sum, r) => sum + r.valor_cdps_elaborados, 0)
  const totalDisponible = rubrosTipoC.reduce((sum, r) => sum + r.disponible, 0)
  
  const formatCurrency = (value: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  }

  const rubrosConError = rubrosTipoC.filter(r => r.error).length
  const rubrosConSaldo = rubrosTipoC.filter(r => r.disponible > 0).length
  const rubrosSinSaldo = rubrosTipoC.filter(r => r.disponible <= 0).length

  return (
    <div className="space-y-4">
      {/* Tarjetas de resumen principal */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <Calculator className="h-5 w-5 text-blue-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Presupuesto Actual</p>
                <p className="text-lg font-bold text-blue-600">
                  {formatCurrency(totalPresupuestoActual)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <TrendingDown className="h-5 w-5 text-orange-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Comprometido (RPs)</p>
                <p className="text-lg font-bold text-orange-600">
                  {formatCurrency(totalComprometido)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <AlertTriangle className="h-5 w-5 text-yellow-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">CDPs Elaborados</p>
                <p className="text-lg font-bold text-yellow-600">
                  {formatCurrency(totalCDPsElaborados)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <TrendingUp className="h-5 w-5 text-green-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Disponible</p>
                <p className="text-lg font-bold text-green-600">
                  {formatCurrency(totalDisponible)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Resumen de estados */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <Eye className="h-4 w-4" />
            Resumen del Árbol Presupuestal
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="text-center">
              <p className="text-2xl font-bold text-gesprecon-fog">{rubros.length}</p>
              <p className="text-sm text-muted-foreground">Total Rubros (A + C)</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-green-600">{rubrosConSaldo}</p>
              <p className="text-sm text-muted-foreground">Con Saldo</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-red-600">{rubrosSinSaldo}</p>
              <p className="text-sm text-muted-foreground">Sin Saldo</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-orange-600">{rubrosConError}</p>
              <p className="text-sm text-muted-foreground">Con Errores</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Información adicional */}
      <Card className="bg-blue-50 border-blue-200">
        <CardContent className="p-4">
          <div className="flex items-start space-x-3">
            <Info className="h-5 w-5 text-blue-600 mt-0.5" />
            <div className="space-y-1">
              <p className="text-sm font-medium text-blue-900">
                Visualización completa del árbol presupuestal
              </p>
              <p className="text-sm text-blue-700">
                Se muestran todos los rubros (auxiliares y cuentas finales). 
                Los cálculos de disponibilidad aplican solo a las cuentas finales (tipo C).
                La estructura jerárquica se muestra con indentación visual.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
