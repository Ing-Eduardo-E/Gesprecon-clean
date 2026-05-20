/**
 * Componente para mostrar vista previa de Modificaciones Presupuestales de Ingresos
 * Específico para FormularioReportesPresupuestales
 * Incluye encabezado con datos de empresa y período
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Eye, Building2, Calendar, FileSpreadsheet } from 'lucide-react'

interface RegistroModificacionIngreso {
  articulo: string
  detalle: string
  presupuesto_inicial: number
  modificaciones_adiciones_ma: number
  modificaciones_adiciones_em: number
  modificaciones_reducciones_ma: number
  modificaciones_reducciones_em: number
  presupuesto_modificado: number
}

interface ModificacionesIngresosProps {
  registros: RegistroModificacionIngreso[]
  vigenciaFiscal: number
  empresaNombre: string
  mesHasta?: number
  empresaNit?: string
  empresaDireccion?: string
}

// Nombres de meses en español
const MESES = [
  '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]

export const ModificacionesIngresos: React.FC<ModificacionesIngresosProps> = ({
  registros,
  vigenciaFiscal,
  empresaNombre,
  mesHasta = 12,
  empresaNit,
  empresaDireccion
}) => {
  const formatearMoneda = (valor: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(valor)
  }

  const mesNombre = MESES[mesHasta] || 'Diciembre'

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm flex items-center gap-2">
          <Eye className="h-4 w-4" />
          Vista Previa - Modificaciones Presupuestales de Ingresos
          <Badge variant="secondary" className="text-xs">
            {registros.length} registros
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent>
        {/* Encabezado del reporte con datos de empresa */}
        <div className="mb-4 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-100">
          <div className="text-center space-y-1">
            {/* Logo y nombre de empresa */}
            <div className="flex items-center justify-center gap-2 mb-2">
              <Building2 className="h-5 w-5 text-blue-600" />
              <h3 className="text-lg font-bold text-gray-800">{empresaNombre}</h3>
            </div>
            
            {/* NIT y dirección */}
            {empresaNit && (
              <p className="text-sm text-gray-600">NIT: {empresaNit}</p>
            )}
            {empresaDireccion && (
              <p className="text-xs text-gray-500">{empresaDireccion}</p>
            )}
            
            {/* Separador */}
            <div className="my-2 h-px bg-blue-200" />
            
            {/* Título del reporte */}
            <div className="flex items-center justify-center gap-2">
              <FileSpreadsheet className="h-4 w-4 text-indigo-600" />
              <h4 className="text-sm font-semibold text-gray-700">
                REPORTE DE MODIFICACIONES PRESUPUESTALES DE INGRESOS
              </h4>
            </div>
            
            {/* Período */}
            <div className="flex items-center justify-center gap-2 text-xs text-gray-600">
              <Calendar className="h-3 w-3" />
              <span>Vigencia {vigenciaFiscal} - Acumulado hasta {mesNombre}</span>
            </div>
          </div>
        </div>

        {/* Tabla de datos */}
        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead className="bg-gray-50 border-b">
              <tr>
                <th className="px-2 py-1 text-left font-medium text-gray-700 border">Artículo</th>
                <th className="px-2 py-1 text-left font-medium text-gray-700 border">Detalle</th>
                <th className="px-2 py-1 text-right font-medium text-gray-700 border">Presupuesto Inicial</th>
                <th className="px-2 py-1 text-center font-medium text-gray-700 border" colSpan={3}>Modificaciones Adiciones</th>
                <th className="px-2 py-1 text-center font-medium text-gray-700 border" colSpan={3}>Modificaciones Reducciones</th>
                <th className="px-2 py-1 text-right font-medium text-gray-700 border">Presupuesto Modificado</th>
              </tr>
              <tr className="bg-gray-50">
                <th className="px-2 py-1 border"></th>
                <th className="px-2 py-1 border"></th>
                <th className="px-2 py-1 border"></th>
                <th className="px-1 py-1 text-center text-[10px] font-medium text-gray-600 border">M.A.</th>
                <th className="px-1 py-1 text-center text-[10px] font-medium text-gray-600 border">E.M.</th>
                <th className="px-1 py-1 text-center text-[10px] font-medium text-gray-600 border">Total</th>
                <th className="px-1 py-1 text-center text-[10px] font-medium text-gray-600 border">M.A.</th>
                <th className="px-1 py-1 text-center text-[10px] font-medium text-gray-600 border">E.M.</th>
                <th className="px-1 py-1 text-center text-[10px] font-medium text-gray-600 border">Total</th>
                <th className="px-2 py-1 border"></th>
              </tr>
            </thead>
            <tbody className="bg-white">
              {registros.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-gray-500">
                    No hay modificaciones presupuestales para mostrar
                    <br />
                    <span className="text-xs">Configure los parámetros y genere la vista previa</span>
                  </td>
                </tr>
              ) : (
                registros.slice(0, 10).map((registro, index) => (
                  <tr key={index} className="border-b hover:bg-gray-50">
                    <td className="px-2 py-1 border font-mono text-[11px]">{registro.articulo}</td>
                    <td className="px-2 py-1 border text-[11px]">{registro.detalle}</td>
                    <td className="px-2 py-1 border text-right text-[11px]">
                      {formatearMoneda(registro.presupuesto_inicial || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[11px]">
                      {formatearMoneda(registro.modificaciones_adiciones_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[11px]">
                      {formatearMoneda(registro.modificaciones_adiciones_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[11px] font-medium">
                      {formatearMoneda((registro.modificaciones_adiciones_ma || 0) + (registro.modificaciones_adiciones_em || 0))}
                    </td>
                    <td className="px-1 py-1 border text-right text-[11px]">
                      {formatearMoneda(registro.modificaciones_reducciones_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[11px]">
                      {formatearMoneda(registro.modificaciones_reducciones_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[11px] font-medium">
                      {formatearMoneda((registro.modificaciones_reducciones_ma || 0) + (registro.modificaciones_reducciones_em || 0))}
                    </td>
                    <td className="px-2 py-1 border text-right text-[11px] font-semibold">
                      {formatearMoneda(registro.presupuesto_modificado || 0)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        
        {registros.length > 10 && (
          <div className="mt-2 text-xs text-gray-500 text-center">
            Mostrando 10 de {registros.length} registros en la vista previa.
            El reporte Excel/PDF incluirá todos los registros.
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default ModificacionesIngresos