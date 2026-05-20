/**
 * Componente ImportacionRubros
 * Interfaz para importar rubros desde archivos CSV
 * Basado en la imagen 4_ImportarPresupuestos.png
 */

import { Card, CardContent, CardHeader } from '@/components/ui/card'  
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  ArrowLeft, 
  Settings, 
  Upload,
  FileText,
  HelpCircle
} from 'lucide-react'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import ImportacionCSVComponent from '../ImportacionCSVComponent'
import type { EstadisticasImportacion } from '@/services/importacionService'
import { useTutorial } from '@/hooks/tutorials/useTutorial'
import { importacionRubrosTutorial } from '@/hooks/tutorials/tutorialConfigs'

interface Props {
  tipoPresupuesto: TipoPresupuesto
  onVolver: () => void
  onImportacionExitosa: (estadisticas: EstadisticasImportacion) => void
}

export default function ImportacionRubros({ tipoPresupuesto, onVolver, onImportacionExitosa }: Props) {
  // Nota: La información de la empresa se obtiene del contexto de autenticación (user.empresa)
  // Este componente ya no necesita la información de la empresa directamente, se maneja en el hook useImportacionCSV
  const empresaInfo = {
    tipo: 'CCPET', // Valor por defecto - se puede obtener de otra fuente si es necesario
    tipoEntidad: 'PUBLICA', // Valor por defecto
    nombre: 'Empresa' // Valor por defecto
  }
  
  // Hook de tutoriales
  const { startTutorial } = useTutorial()

  const handleImportacionExitosa = (estadisticas: EstadisticasImportacion) => {
    onImportacionExitosa(estadisticas)
  }

  return (
    <div className="space-y-2">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={onVolver}
            className="gap-1 h-7 px-2"
          >
            <ArrowLeft className="h-3 w-3" />
            Volver
          </Button>
          <div>
            <h1 className="text-base font-bold text-gesprecon-fog">
              Crear Rubros - {tipoPresupuesto === TipoPresupuesto.INGRESO ? 'Ingresos' : 'Gastos'}
            </h1>
            <p className="text-xs text-muted-foreground">
              Gestión de {tipoPresupuesto === TipoPresupuesto.INGRESO ? 'ingresos' : 'gastos'} presupuestales
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1">
          <Button
            variant="outline"
            size="sm"
            onClick={() => startTutorial(importacionRubrosTutorial, true)}
            className="h-7 px-2 gap-1 hover:bg-blue-50 hover:border-blue-300"
            title="Ver tutorial de importación"
          >
            <HelpCircle className="h-3 w-3 text-blue-600" />
            <span className="text-xs">Ayuda</span>
          </Button>
          <Badge className="bg-blue-100 text-blue-700 border-blue-200 text-xs px-1 py-0">
            {empresaInfo.tipo}
          </Badge>
          <Badge variant="outline" className="text-green-600 border-green-200 text-xs px-1 py-0">
            Auto
          </Badge>
        </div>
      </div>

      {/* Controles de pestañas */}
      <Card>
        <CardHeader className="pb-2 pt-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1">
                <Settings className="h-3 w-3 text-blue-600" />
                <span className="font-medium text-blue-600 text-sm">
                  {tipoPresupuesto === TipoPresupuesto.INGRESO ? 'Ingresos' : 'Gastos'}
                </span>
              </div>
              
              {/* Pestañas */}
              <div className="flex border rounded-md overflow-hidden">
                <button 
                  onClick={onVolver}
                  className="px-2 py-0.5 text-xs bg-gray-100 text-gray-600 hover:bg-gray-200 flex items-center gap-1"
                >
                  <FileText className="h-3 w-3" />
                  Manual
                </button>
                <button className="px-2 py-0.5 text-xs bg-red-500 text-white flex items-center gap-1" data-tutorial="tab-csv">
                  <Upload className="h-3 w-3" />
                  CSV
                </button>
              </div>
            </div>
          </div>
        </CardHeader>
        
        <CardContent className="pt-2">
          {/* Información de la empresa */}
          <div className="mb-3 p-2 bg-blue-50 rounded-lg border border-blue-200">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-medium text-blue-900 text-sm">
                  Importar {tipoPresupuesto === TipoPresupuesto.INGRESO ? 'INGRESOS' : 'GASTOS'} desde Excel/CSV
                </h3>
                <p className="text-xs text-blue-700 mt-0.5">{empresaInfo.nombre}</p>
              </div>
              <div className="flex items-center gap-1">
                <Badge className="bg-blue-100 text-blue-800 border-blue-300 text-xs px-1 py-0">
                  {empresaInfo.tipoEntidad}
                </Badge>
                {empresaInfo.tipoEntidad === 'EICE' && (
                  <Badge variant="outline" className="text-orange-600 border-orange-300 text-xs px-1 py-0">
                    Con centros de costos
                  </Badge>
                )}
              </div>
            </div>
          </div>


          {/* Componente de importación existente - ya completo */}
          <ImportacionCSVComponent
            tipoPresupuesto={tipoPresupuesto}
            onImportacionExitosa={handleImportacionExitosa}
          />
        </CardContent>
      </Card>
    </div>
  )
}