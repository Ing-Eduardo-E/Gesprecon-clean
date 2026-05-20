import React from 'react'
import type { PlantillaContableNomina } from '../types/integration.types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { TrendingUp, Eye } from 'lucide-react'

export interface LiquidacionNomina {
  id: string
  periodo: {
    mes: number
    año: number
  }
  resumen: {
    total_devengado: number
    total_descuentos: number
    total_prestaciones: number
    total_parafiscales: number
  }
}

export interface AsientoContable {
  id: string
  numero: string
  fecha: string
  descripcion: string
  total_debito: number
  total_credito: number
}

export interface GenerarAsientoContableModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  liquidacionNomina?: LiquidacionNomina // Datos de la liquidación de nómina
  onSuccess?: (asientoContable: AsientoContable) => void
}

  export function generarDetallesDesdePlantilla(plantilla: PlantillaContableNomina, liquidacion: LiquidacionNomina) {
    // Esta función genera los detalles del asiento basados en la plantilla
    // y los datos de la liquidación de nómina
    
    if (!liquidacion?.resumen) {
      return []
    }
    
    const { total_devengado, total_descuentos, total_prestaciones, total_parafiscales } = liquidacion.resumen
    
    // Generar detalles basados en la plantilla y los valores de la liquidación
    const detalles = []
    
    // Detalle para el débito (gastos de nómina)
    // Generar detalles básicos basados en la liquidación
    // Detalle para el débito (gastos de nómina)
    detalles.push({
      cuenta_contable: '510505', // Cuenta de gastos de nómina
      nombre_cuenta: 'Gastos de Nómina',
      descripcion: `Gastos de nómina - ${liquidacion.periodo?.mes}/${liquidacion.periodo?.año}`,
      tercero: '',
      centro_costo: '',
      valor_debito: total_devengado,
      valor_credito: 0
    })
    
    // Detalle para el crédito (salarios por pagar)
    detalles.push({
      cuenta_contable: '210505', // Cuenta de salarios por pagar
      nombre_cuenta: 'Salarios por Pagar',
      descripcion: `Salarios por pagar - ${liquidacion.periodo?.mes}/${liquidacion.periodo?.año}`,
      tercero: '',
      centro_costo: '',
      valor_debito: 0,
      valor_credito: total_devengado - total_descuentos
    })
    
    // Detalle para descuentos (seguridad social, retenciones)
    if (total_descuentos > 0) {
      detalles.push({
        cuenta_contable: '237015', // Cuenta de descuentos
        nombre_cuenta: 'Descuentos de Nómina',
        descripcion: `Descuentos de nómina - ${liquidacion.periodo?.mes}/${liquidacion.periodo?.año}`,
        tercero: '',
        centro_costo: '',
        valor_debito: 0,
        valor_credito: total_descuentos
      })
    }
    
    // Detalle para prestaciones sociales
    if (total_prestaciones > 0) {
      detalles.push({
        cuenta_contable: '237025', // Cuenta de prestaciones
        nombre_cuenta: 'Prestaciones Sociales',
        descripcion: `Prestaciones sociales - ${liquidacion.periodo?.mes}/${liquidacion.periodo?.año}`,
        tercero: '',
        centro_costo: '',
        valor_debito: 0,
        valor_credito: total_prestaciones
      })
    }
    
    // Detalle para parafiscales
    if (total_parafiscales > 0) {
      detalles.push({
        cuenta_contable: '237035', // Cuenta de parafiscales
        nombre_cuenta: 'Aportes Parafiscales',
        descripcion: `Aportes parafiscales - ${liquidacion.periodo?.mes}/${liquidacion.periodo?.año}`,
        tercero: '',
        centro_costo: '',
        valor_debito: 0,
        valor_credito: total_parafiscales
      })
    }
    
    return detalles
  }


  export const formatearMoneda = (valor: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP'
    }).format(valor)
  }

  export const tiposOrigen = [
    { value: 'LIQUIDACION_NOMINA', label: 'Liquidación de Nómina' },
    { value: 'PRESTACIONES_SOCIALES', label: 'Prestaciones Sociales' },
    { value: 'VALENCIA', label: 'Valencia' },
    { value: 'VACACIONES', label: 'Vacaciones' }
  ]


interface DetalleAsiento {
  cuenta_contable: string
  nombre_cuenta: string
  descripcion: string
  nombre_tercero?: string
  centro_costo?: string
  valor_debito: number
  valor_credito: number
}

interface DetallesAsientoTableProps {
  detalles: DetalleAsiento[]
  totalDebito: number
  totalCredito: number
}

export function DetallesAsientoTable({ detalles, totalDebito, totalCredito }: DetallesAsientoTableProps) {
  const formatearMoneda2 = (valor: number) =>
    new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP' }).format(valor)
  return (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4" />
                3. Detalles del Asiento
              </CardTitle>
              <CardDescription>
                Detalles de las cuentas contables del asiento.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Resumen de totales */}
                <div className="p-4 bg-gray-50 rounded-md">
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <p className="text-sm text-gray-500">Total Débito</p>
                      <p className="text-xl font-bold text-nomin-accent-copper">
                        {formatearMoneda2(totalDebito)}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-500">Total Crédito</p>
                      <p className="text-xl font-bold text-green-600">
                        {formatearMoneda2(totalCredito)}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-500">Diferencia</p>
                      <p className={`text-xl font-bold ${totalDebito === totalCredito ? 'text-gray-600' : 'text-red-600'}`}>
                        {formatearMoneda2(Math.abs(totalDebito - totalCredito))}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Tabla de detalles */}
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse border border-gray-200">
                    <thead>
                      <tr className="bg-gray-50">
                        <th className="border border-gray-200 px-4 py-2 text-left">Cuenta</th>
                        <th className="border border-gray-200 px-4 py-2 text-left">Descripción</th>
                        <th className="border border-gray-200 px-4 py-2 text-left">Tercero</th>
                        <th className="border border-gray-200 px-4 py-2 text-center">Centro Costo</th>
                        <th className="border border-gray-200 px-4 py-2 text-right">Débito</th>
                        <th className="border border-gray-200 px-4 py-2 text-right">Crédito</th>
                        <th className="border border-gray-200 px-4 py-2 text-center">Acciones</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detalles.map((detalle, index) => (
                        <tr key={index} className="hover:bg-gray-50">
                          <td className="border border-gray-200 px-4 py-2">
                            <div>
                              <p className="font-medium">{detalle.cuenta_contable}</p>
                              <p className="text-sm text-gray-500">{detalle.nombre_cuenta}</p>
                            </div>
                          </td>
                          <td className="border border-gray-200 px-4 py-2">
                            {detalle.descripcion}
                          </td>
                          <td className="border border-gray-200 px-4 py-2">
                            {detalle.nombre_tercero || '-'}
                          </td>
                          <td className="border border-gray-200 px-4 py-2 text-center">
                            {detalle.centro_costo || '-'}
                          </td>
                          <td className="border border-gray-200 px-4 py-2 text-right">
                            {formatearMoneda2(detalle.valor_debito)}
                          </td>
                          <td className="border border-gray-200 px-4 py-2 text-right">
                            {formatearMoneda2(detalle.valor_credito)}
                          </td>
                          <td className="border border-gray-200 px-4 py-2 text-center">
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                // Aquí podríamos permitir editar o eliminar el detalle
                              }}
                            >
                              <Eye className="h-3 w-3" />
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </CardContent>
          </Card>


  );
}
