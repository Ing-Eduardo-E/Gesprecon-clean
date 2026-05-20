/**
 * Página contenedora para el Reporte de Movimientos y Saldos Mensuales
 * 
 * Proporciona navegación y contexto para el componente de reporte
 */
import ReporteMovimientosMensuales from '../components/ReporteMovimientosMensuales'

export default function ReporteMovimientosMensualesPage() {
  return (
    <div className="container mx-auto py-6 px-4 bg-pres-bg min-h-screen">
      <ReporteMovimientosMensuales />
    </div>
  )
}
