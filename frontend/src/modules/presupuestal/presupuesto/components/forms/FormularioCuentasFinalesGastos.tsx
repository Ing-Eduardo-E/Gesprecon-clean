/**
 * Tabla de cuentas finales de gastos
 * Utiliza el nuevo hook específico para mostrar SOLO cuentas tipo 'C'
 * No afecta otros formularios que usen el servicio original
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { RefreshCw, X } from 'lucide-react'
import { TablaRubrosGastos } from './TablaRubrosGastos'
import { ResumenPresupuestalGastos } from './ResumenPresupuestalGastos'
import { useCuentasFinalesGastos } from '../../hooks/useCuentasFinalesGastos'

interface FormularioCuentasFinalesGastosProps {
  onCerrar?: () => void
}

export const FormularioCuentasFinalesGastos: React.FC<FormularioCuentasFinalesGastosProps> = ({ onCerrar }) => {
  const {
    rubros,
    loading,
    error,
    filtroTexto,
    setFiltroTexto,
    recargarDatos
  } = useCuentasFinalesGastos()

  if (loading) {
    return (
      <Card className="h-96">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Cargando Cuentas Finales de Gastos...
            {onCerrar && (
              <Button variant="outline" size="sm" onClick={onCerrar}>
                <X className="h-4 w-4" />
              </Button>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex items-center justify-center h-64">
          <RefreshCw className="h-8 w-8 animate-spin text-gray-400" />
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="h-96">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Error al Cargar Cuentas Finales
            {onCerrar && (
              <Button variant="outline" size="sm" onClick={onCerrar}>
                <X className="h-4 w-4" />
              </Button>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex items-center justify-center h-64">
          <div className="text-center">
            <p className="text-red-600 mb-4">{error}</p>
            <Button onClick={recargarDatos} variant="outline">
              <RefreshCw className="h-4 w-4 mr-2" />
              Reintentar
            </Button>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-4 bg-pres-bg min-h-screen p-6">
      {/* Header con botón de cerrar y actualizar */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center justify-between">
            Presupuesto de Gastos - Solo Cuentas Finales
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={recargarDatos}>
                <RefreshCw className="h-4 w-4 mr-2" />
                Actualizar
              </Button>
              {onCerrar && (
                <Button variant="outline" size="sm" onClick={onCerrar}>
                  <X className="h-4 w-4" />
                </Button>
              )}
            </div>
          </CardTitle>
        </CardHeader>
      </Card>

      {/* Resumen presupuestal */}
      <ResumenPresupuestalGastos rubros={rubros} />

      {/* Tabla de rubros - solo cuentas finales */}
      <TablaRubrosGastos 
        rubros={rubros}
        filtro={filtroTexto}
        onFiltroChange={setFiltroTexto}
      />
    </div>
  )
}
