/**
 * Página: Reporte de CDPs por Rubro
 * 
 * Permite seleccionar un rubro y ver todos los CDPs que lo afectan
 */
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { FileText, Search, X, ArrowLeft } from 'lucide-react'
import { useEmpresa } from '@/modules/gestion-empresas'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import RubroPresupuestalSelector from '@/modules/presupuestal/disponibilidades/components/RubroPresupuestalSelector'
import ReporteCDPsPorRubro from '../components/ReporteCDPsPorRubro'

export default function ReporteCDPsPorRubroPage() {
  const navigate = useNavigate()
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

  const handleCerrar = () => {
    navigate(-1)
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
        <ReporteCDPsPorRubro 
          rubroId={rubroSeleccionado}
          vigencia={vigenciaActual.anio}
          onClose={handleVolverSeleccion}
        />
      </div>
    )
  }

  return (
    <div className="p-8 space-y-6 bg-pres-bg min-h-screen">
      {/* Header con botón de cierre */}
      <Card className="bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-pres-bg-card dark:to-pres-bg-card border-blue-200 dark:border-blue-800">
        <CardHeader className="pb-4">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-2xl font-bold text-blue-800 dark:text-blue-100 flex items-center gap-2">
                <FileText className="h-6 w-6" />
                Reporte de CDPs por Rubro
              </CardTitle>
              <CardDescription className="text-blue-700 dark:text-blue-300 mt-1">
                Consulte todos los CDPs que afectan un rubro específico • Vigencia {vigenciaActual.anio}
              </CardDescription>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleCerrar}
              className="h-8 w-8 p-0 hover:bg-red-50 hover:border-red-300 dark:hover:bg-red-900/30 dark:hover:border-red-700"
              title="Cerrar y volver"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </CardHeader>
      </Card>

      {/* Selector de Rubro */}
      <Card className="border-pres-border bg-pres-bg-card transition-all hover:shadow-md">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg text-pres-text">
            <Search className="h-5 w-5 text-blue-600 dark:text-blue-400" />
            Selección de Rubro
          </CardTitle>
          <CardDescription className="text-pres-text-secondary">
            Seleccione el rubro presupuestal para generar el reporte
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-2">
            <Label htmlFor="rubro" className="text-sm font-medium text-pres-text-secondary">
              Rubro Presupuestal de Gastos
            </Label>
            <RubroPresupuestalSelector
              value={rubroSeleccionado}
              onValueChange={(rubroId) => {
                setRubroSeleccionado(rubroId)
                setMostrarReporte(false)
              }}
              tipoPresupuesto="GASTO"
              mostrarSaldo={true}
              placeholder="Buscar por código o nombre del rubro..."
            />
            <p className="text-xs text-pres-text-muted">
              Escriba al menos 2 caracteres para buscar en todos los rubros disponibles
            </p>
          </div>

          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={handleCerrar}
              className="gap-2"
            >
              <ArrowLeft className="h-4 w-4" />
              Volver
            </Button>
            <Button
              onClick={handleGenerarReporte}
              disabled={!rubroSeleccionado}
              className="gap-2 bg-blue-600 hover:bg-blue-700 dark:bg-blue-700 dark:hover:bg-blue-600"
            >
              <Search className="h-4 w-4" />
              Generar Reporte
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Card de información */}
      <Card className="bg-blue-50 dark:bg-blue-950/40 border-blue-200 dark:border-blue-800 transition-all hover:shadow-md">
        <CardContent className="p-6">
          <h3 className="font-semibold text-blue-900 dark:text-blue-100 mb-2">ℹ️ Información</h3>
          <ul className="text-sm text-blue-800 dark:text-blue-200 space-y-1 list-disc list-inside">
            <li>Este reporte muestra todos los CDPs que han sido cargados al rubro seleccionado</li>
            <li>Incluye CDPs en estado ELABORADO, CERTIFICADO y ANULADO</li>
            <li>Para CDPs multirrubro, se muestra el valor específico asignado al rubro</li>
            <li>Puede filtrar por estado y rango de fechas una vez generado el reporte</li>
            <li>El reporte puede ser impreso o exportado a Excel</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  )
}
