/**
 * Página: Reportes de Modificaciones Presupuestales
 * 
 * Permite seleccionar entre el reporte de ingresos o gastos
 */
import { useState } from 'react'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { TrendingUp, TrendingDown } from 'lucide-react'
import ReporteModificacionesPresupuesto from '../components/ReporteModificacionesPresupuesto'

export default function ReporteModificacionesPage() {
  const [tipoActivo, setTipoActivo] = useState<'ingresos' | 'gastos'>('ingresos')

  return (
    <div className="min-h-screen bg-pres-bg py-6">
      <div className="max-w-7xl mx-auto px-6">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-pres-text">
            Reportes de Modificaciones Presupuestales
          </h1>
          <p className="text-sm text-pres-text-secondary mt-1">
            Análisis detallado de adiciones, reducciones y traslados por rubro presupuestal.
          </p>
        </div>

        {/* Tabs para seleccionar tipo de reporte */}
        <Tabs value={tipoActivo} onValueChange={(v) => setTipoActivo(v as 'ingresos' | 'gastos')}>
          <TabsList className="mb-6">
            <TabsTrigger value="ingresos" className="gap-2">
              <TrendingUp className="h-4 w-4" />
              Presupuesto de Ingresos
            </TabsTrigger>
            <TabsTrigger value="gastos" className="gap-2">
              <TrendingDown className="h-4 w-4" />
              Presupuesto de Gastos
            </TabsTrigger>
          </TabsList>

          <TabsContent value="ingresos">
            <ReporteModificacionesPresupuesto tipo="ingresos" />
          </TabsContent>

          <TabsContent value="gastos">
            <ReporteModificacionesPresupuesto tipo="gastos" />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}
