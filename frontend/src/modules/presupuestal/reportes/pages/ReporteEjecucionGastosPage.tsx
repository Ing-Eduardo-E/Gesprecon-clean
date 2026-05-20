/**
 * Página: Reporte de Ejecución Presupuestal de Gastos
 * 
 * Informe de ejecución del presupuesto de gastos mostrando:
 * - Modificaciones (adiciones, reducciones, créditos, contracréditos) con M.A./E.M./Total
 * - Apropiación Final
 * - Compromisos (RPs expedidos) con M.A./E.M./Total  
 * - Pagos (PPs confirmados) con M.A./E.M./Total
 * - Saldo Por Pagar
 */
import ReporteEjecucionGastos from '../components/ReporteEjecucionGastos'
import { FileSpreadsheet } from 'lucide-react'

export default function ReporteEjecucionGastosPage() {
  return (
    <div className="min-h-screen bg-pres-bg py-6">
      <div className="max-w-[98%] mx-auto px-6">
        {/* Header */}
        <div className="mb-6">
          <div className="flex items-center gap-3 mb-2">
            <FileSpreadsheet className="h-7 w-7 text-purple-600 dark:text-purple-500" />
            <h1 className="text-2xl font-bold text-pres-text">
              Informe de Ejecución Presupuestal de Gastos
            </h1>
          </div>
          <p className="text-sm text-pres-text-secondary mt-1">
            Desglose completo del presupuesto de gastos: modificaciones, compromisos (RPs), pagos realizados (PPs) y saldo por pagar.
            Este reporte es requerido por la Contraloría General para el seguimiento de la ejecución presupuestal.
          </p>
        </div>

        {/* Reporte */}
        <ReporteEjecucionGastos />
      </div>
    </div>
  )
}
