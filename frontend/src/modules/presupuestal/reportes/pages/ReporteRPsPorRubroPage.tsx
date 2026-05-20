/**
 * Página: Reporte de RPs por Rubro
 * 
 * Permite seleccionar un rubro y ver todos los RPs que lo afectan
 */
import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { FileCheck, Search } from 'lucide-react'
import { useEmpresa } from '@/modules/gestion-empresas'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import RubroPresupuestalSelector from '@/modules/presupuestal/disponibilidades/components/RubroPresupuestalSelector'
import ReporteRPsPorRubro from '../components/ReporteRPsPorRubro'

export default function ReporteRPsPorRubroPage() {
  const { empresa: empresaActual } = useEmpresa()
  const { vigenciaActual } = useVigenciaContext()
  const [rubroSeleccionado, setRubroSeleccionado] = useState<number | undefined>(undefined)
  const [mostrarReporte, setMostrarReporte] = useState(false)

  const handleGenerarReporte = () => {
    if (rubroSeleccionado) {
      setMostrarReporte(true)
    }
  }

  const handleVolverSeleccion = () => {
    setMostrarReporte(false)
  }

  if (!empresaActual) {
    return (
      <div className="p-8">
        <Card className="border-pres-border bg-pres-bg-card">
          <CardContent className="p-8">
            <p className="text-center text-pres-text-muted">
              Seleccione una empresa para continuar
            </p>
          </CardContent>
        </Card>
      </div>
    )
  }

  if (!vigenciaActual) {
    return (
      <div className="p-8">
        <Card className="border-pres-border bg-pres-bg-card">
          <CardContent className="p-8">
            <p className="text-center text-pres-text-muted">
              No hay vigencia fiscal activa
            </p>
          </CardContent>
        </Card>
      </div>
    )
  }

  if (mostrarReporte && rubroSeleccionado) {
    return (
      <div className="p-8">
        <ReporteRPsPorRubro 
          rubroId={rubroSeleccionado}
          vigencia={vigenciaActual.anio}
          onClose={handleVolverSeleccion}
        />
      </div>
    )
  }

  return (
    <div className="p-8 space-y-6 bg-pres-bg min-h-screen">
      <div>
        <h1 className="text-3xl font-bold text-pres-text">Reporte de RPs por Rubro</h1>
        <p className="text-pres-text-secondary mt-2">
          Consulte todos los Registros Presupuestales (RPs) que afectan un rubro específico
        </p>
      </div>

      <Card className="border-pres-border bg-pres-bg-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-pres-text">
            <FileCheck className="h-5 w-5 text-green-600 dark:text-green-500" />
            Selección de Rubro
          </CardTitle>
          <CardDescription className="text-pres-text-secondary">
            Vigencia Fiscal: <span className="font-semibold text-pres-text">{vigenciaActual.anio}</span> - Seleccione el rubro presupuestal para generar el reporte
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-2">
            <Label htmlFor="rubro" className="text-pres-text-secondary">Rubro Presupuestal</Label>
            <RubroPresupuestalSelector
              value={rubroSeleccionado}
              onValueChange={(rubroId) => {
                setRubroSeleccionado(rubroId)
                setMostrarReporte(false)
              }}
              tipoPresupuesto="GASTO"
              mostrarSaldo={true}
              placeholder="Seleccione un rubro de gastos..."
            />
          </div>

          <div className="flex justify-end">
            <Button
              onClick={handleGenerarReporte}
              disabled={!rubroSeleccionado}
              className="gap-2 bg-green-600 hover:bg-green-700"
            >
              <Search className="h-4 w-4" />
              Generar Reporte
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-green-50 dark:bg-green-950/40 border-green-200 dark:border-green-800">
        <CardContent className="p-6">
          <h3 className="font-semibold text-green-900 dark:text-green-100 mb-2">ℹ️ Información</h3>
          <ul className="text-sm text-green-800 dark:text-green-200 space-y-1 list-disc list-inside">
            <li>Este reporte muestra todos los RPs que han sido cargados al rubro seleccionado</li>
            <li>Incluye RPs en todos los estados: BORRADOR, EXPEDIDO, ANULADO, EJECUTADO y PARCIALMENTE EJECUTADO</li>
            <li>Para RPs multirrubro, se muestra el valor específico asignado al rubro</li>
            <li>Puede filtrar por estado, tipo de contrato y rango de fechas una vez generado el reporte</li>
            <li>Incluye información sobre las obligaciones generadas y saldos por obligar</li>
            <li>El reporte puede ser impreso o exportado a Excel</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  )
}