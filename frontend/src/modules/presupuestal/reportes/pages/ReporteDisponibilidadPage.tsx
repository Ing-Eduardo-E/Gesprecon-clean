/**
 * Página: Reporte de Disponibilidad Presupuestal
 * 
 * Muestra el reporte de disponibilidad del presupuesto de gastos,
 * incluyendo apropiación final, CDPs certificados y saldo disponible.
 */
import ReporteDisponibilidadPresupuestal from '../components/ReporteDisponibilidadPresupuestal'
import { FileBarChart } from 'lucide-react'

export default function ReporteDisponibilidadPage() {
  return (
    <div className="min-h-screen bg-pres-bg py-6">
      <div className="max-w-7xl mx-auto px-6">
        {/* Header */}
        <div className="mb-6">
          <div className="flex items-center gap-3 mb-2">
            <FileBarChart className="h-7 w-7 text-green-600 dark:text-green-500" />
            <h1 className="text-2xl font-bold text-pres-text">
              Reporte de Disponibilidad Presupuestal
            </h1>
          </div>
          <p className="text-sm text-pres-text-secondary mt-1">
            Consulte el saldo disponible en cada rubro considerando la apropiación final y los CDPs certificados.
            Este reporte le permite conocer cuánto presupuesto tiene disponible para generar nuevos CDPs.
          </p>
        </div>

        {/* Reporte */}
        <ReporteDisponibilidadPresupuestal />
      </div>
    </div>
  )
}
