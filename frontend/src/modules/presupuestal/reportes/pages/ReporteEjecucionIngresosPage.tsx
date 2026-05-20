/**
 * Página: Reporte de Ejecución Presupuestal de Ingresos
 * 
 * Muestra el detalle de:
 * - Modificaciones (Adiciones + Reducciones)
 * - Saldo Final (Apropiación Definitiva)
 * - Ejecución (Recaudos M.A., E.M., Total)
 * - Presupuesto por Ejecutar
 */
import ReporteEjecucionIngresos from '../components/ReporteEjecucionIngresos'

export default function ReporteEjecucionIngresosPage() {
  return (
    <div className="min-h-screen bg-pres-bg py-6">
      <div className="max-w-[1600px] mx-auto px-6">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-pres-text">
            Reporte de Ejecución Presupuestal de Ingresos
          </h1>
          <p className="text-sm text-pres-text-secondary mt-1">
            Análisis detallado de modificaciones, recaudos y saldo por ejecutar por rubro presupuestal.
          </p>
        </div>

        {/* Componente del Reporte */}
        <ReporteEjecucionIngresos />
      </div>
    </div>
  )
}