/**
 * Componente para mostrar vista previa de Modificaciones Presupuestales de Gastos
 * Específico para FormularioReportesPresupuestales 
 * Incluye encabezado con datos de empresa y período
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Eye, Building2, Calendar, FileSpreadsheet } from 'lucide-react'

interface RegistroModificacionGasto {
  codigo: string
  articulo: string
  descripcion: string // Nombre del rubro presupuestal
  apropiacion_inicial: number
  // Adiciones
  adiciones_ma: number
  adiciones_em: number
  adiciones_total: number
  // Reducciones
  reducciones_ma: number
  reducciones_em: number
  reducciones_total: number
  // Modificaciones
  modificaciones_ma: number
  modificaciones_em: number
  modificaciones_total: number
  // Créditos
  creditos_ma: number
  creditos_em: number
  creditos_total: number
  // ContraCrédito
  contracredito_ma: number
  contracredito_em: number
  contracredito_total: number
  // Final
  apropiacion_final: number
}

interface ModificacionesGastosProps {
  registros: RegistroModificacionGasto[]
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

export const ModificacionesGastos: React.FC<ModificacionesGastosProps> = ({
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

  // Calcular totales por columna
  const calcularTotales = () => {
    const totales = registros.reduce((acc, registro) => ({
      apropiacion_inicial: acc.apropiacion_inicial + (registro.apropiacion_inicial || 0),
      adiciones_ma: acc.adiciones_ma + (registro.adiciones_ma || 0),
      adiciones_em: acc.adiciones_em + (registro.adiciones_em || 0),
      adiciones_total: acc.adiciones_total + (registro.adiciones_total || 0),
      reducciones_ma: acc.reducciones_ma + (registro.reducciones_ma || 0),
      reducciones_em: acc.reducciones_em + (registro.reducciones_em || 0),
      reducciones_total: acc.reducciones_total + (registro.reducciones_total || 0),
      modificaciones_ma: acc.modificaciones_ma + (registro.modificaciones_ma || 0),
      modificaciones_em: acc.modificaciones_em + (registro.modificaciones_em || 0),
      modificaciones_total: acc.modificaciones_total + (registro.modificaciones_total || 0),
      creditos_ma: acc.creditos_ma + (registro.creditos_ma || 0),
      creditos_em: acc.creditos_em + (registro.creditos_em || 0),
      creditos_total: acc.creditos_total + (registro.creditos_total || 0),
      contracredito_ma: acc.contracredito_ma + (registro.contracredito_ma || 0),
      contracredito_em: acc.contracredito_em + (registro.contracredito_em || 0),
      contracredito_total: acc.contracredito_total + (registro.contracredito_total || 0),
      apropiacion_final: acc.apropiacion_final + (registro.apropiacion_final || 0)
    }), {
      apropiacion_inicial: 0,
      adiciones_ma: 0, adiciones_em: 0, adiciones_total: 0,
      reducciones_ma: 0, reducciones_em: 0, reducciones_total: 0,
      modificaciones_ma: 0, modificaciones_em: 0, modificaciones_total: 0,
      creditos_ma: 0, creditos_em: 0, creditos_total: 0,
      contracredito_ma: 0, contracredito_em: 0, contracredito_total: 0,
      apropiacion_final: 0
    })
    return totales
  }

  const totales = calcularTotales()

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm flex items-center gap-2">
          <Eye className="h-4 w-4" />
          Vista Previa - Modificaciones Presupuestales de Gastos
          <Badge variant="secondary" className="text-xs">
            {registros.length} registros
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent>
        {/* Encabezado del reporte con datos de empresa */}
        <div className="mb-4 p-4 bg-gradient-to-r from-orange-50 to-red-50 rounded-lg border border-orange-100">
          <div className="text-center space-y-1">
            {/* Logo y nombre de empresa */}
            <div className="flex items-center justify-center gap-2 mb-2">
              <Building2 className="h-5 w-5 text-orange-600" />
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
            <div className="my-2 h-px bg-orange-200" />
            
            {/* Título del reporte */}
            <div className="flex items-center justify-center gap-2">
              <FileSpreadsheet className="h-4 w-4 text-red-600" />
              <h4 className="text-sm font-semibold text-gray-700">
                REPORTE DE MODIFICACIONES PRESUPUESTALES DE GASTOS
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
          <table className="w-full text-[10px] border-collapse border">
            <thead className="bg-gray-50">
              {/* Primera fila de headers */}
              <tr>
                <th rowSpan={2} className="px-1 py-1 text-left font-medium text-gray-700 border min-w-[80px]">Artículo</th>
                <th rowSpan={2} className="px-1 py-1 text-left font-medium text-gray-700 border min-w-[200px]">Nombre del Rubro</th>
                <th rowSpan={2} className="px-1 py-1 text-center font-medium text-gray-700 border min-w-[80px]">Apropiación Inicial</th>
                <th colSpan={3} className="px-1 py-1 text-center font-medium text-gray-700 border bg-green-50">Adiciones</th>
                <th colSpan={3} className="px-1 py-1 text-center font-medium text-gray-700 border bg-red-50">Reducciones</th>
                <th colSpan={3} className="px-1 py-1 text-center font-medium text-gray-700 border bg-blue-50">Modificaciones</th>
                <th colSpan={3} className="px-1 py-1 text-center font-medium text-gray-700 border bg-yellow-50">Créditos</th>
                <th colSpan={3} className="px-1 py-1 text-center font-medium text-gray-700 border bg-purple-50">ContraCrédito</th>
                <th rowSpan={2} className="px-1 py-1 text-center font-medium text-gray-700 border min-w-[80px]">Apropiación Final</th>
              </tr>
              {/* Segunda fila de sub-headers */}
              <tr>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-green-50">M.A.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-green-50">E.M.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-green-50">TOTAL</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-red-50">M.A.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-red-50">E.M.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-red-50">TOTAL</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-blue-50">M.A.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-blue-50">E.M.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-blue-50">TOTAL</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-yellow-50">M.A.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-yellow-50">E.M.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-yellow-50">TOTAL</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-purple-50">M.A.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-purple-50">E.M.</th>
                <th className="px-1 py-1 text-center text-[9px] font-medium text-gray-600 border bg-purple-50">TOTAL</th>
              </tr>
            </thead>
            <tbody className="bg-white">
              {registros.length === 0 ? (
                <tr>
                  <td colSpan={18} className="px-4 py-8 text-center text-gray-500">
                    No hay modificaciones presupuestales de gastos para mostrar
                    <br />
                    <span className="text-xs">Configure los parámetros y genere la vista previa</span>
                  </td>
                </tr>
              ) : (
                registros.slice(0, 10).map((registro, index) => (
                  <tr key={index} className="border-b hover:bg-gray-50">
                    <td className="px-1 py-1 border text-[10px]">{registro.articulo}</td>
                    <td className="px-1 py-1 border text-[10px] max-w-[200px] truncate" title={registro.descripcion}>
                      {registro.descripcion}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px]">
                      {formatearMoneda(registro.apropiacion_inicial || 0)}
                    </td>
                    {/* Adiciones */}
                    <td className="px-1 py-1 border text-right text-[10px] bg-green-25">
                      {formatearMoneda(registro.adiciones_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] bg-green-25">
                      {formatearMoneda(registro.adiciones_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] font-medium bg-green-50">
                      {formatearMoneda(registro.adiciones_total || 0)}
                    </td>
                    {/* Reducciones */}
                    <td className="px-1 py-1 border text-right text-[10px] bg-red-25">
                      {formatearMoneda(registro.reducciones_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] bg-red-25">
                      {formatearMoneda(registro.reducciones_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] font-medium bg-red-50">
                      {formatearMoneda(registro.reducciones_total || 0)}
                    </td>
                    {/* Modificaciones */}
                    <td className="px-1 py-1 border text-right text-[10px] bg-blue-25">
                      {formatearMoneda(registro.modificaciones_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] bg-blue-25">
                      {formatearMoneda(registro.modificaciones_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] font-medium bg-blue-50">
                      {formatearMoneda(registro.modificaciones_total || 0)}
                    </td>
                    {/* Créditos */}
                    <td className="px-1 py-1 border text-right text-[10px] bg-yellow-25">
                      {formatearMoneda(registro.creditos_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] bg-yellow-25">
                      {formatearMoneda(registro.creditos_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] font-medium bg-yellow-50">
                      {formatearMoneda(registro.creditos_total || 0)}
                    </td>
                    {/* ContraCrédito */}
                    <td className="px-1 py-1 border text-right text-[10px] bg-purple-25">
                      {formatearMoneda(registro.contracredito_ma || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] bg-purple-25">
                      {formatearMoneda(registro.contracredito_em || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] font-medium bg-purple-50">
                      {formatearMoneda(registro.contracredito_total || 0)}
                    </td>
                    <td className="px-1 py-1 border text-right text-[10px] font-semibold">
                      {formatearMoneda(registro.apropiacion_final || 0)}
                    </td>
                  </tr>
                ))
              )}
              {/* Fila de totales */}
              {registros.length > 0 && (
                <tr className="bg-gray-100 font-bold border-t-2 border-gray-400">
                  <td colSpan={2} className="px-1 py-1 border text-center text-[10px] font-bold">TOTALES</td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold">
                    {formatearMoneda(totales.apropiacion_inicial)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-green-100">
                    {formatearMoneda(totales.adiciones_ma)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-green-100">
                    {formatearMoneda(totales.adiciones_em)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-green-200">
                    {formatearMoneda(totales.adiciones_total)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-red-100">
                    {formatearMoneda(totales.reducciones_ma)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-red-100">
                    {formatearMoneda(totales.reducciones_em)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-red-200">
                    {formatearMoneda(totales.reducciones_total)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-blue-100">
                    {formatearMoneda(totales.modificaciones_ma)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-blue-100">
                    {formatearMoneda(totales.modificaciones_em)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-blue-200">
                    {formatearMoneda(totales.modificaciones_total)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-yellow-100">
                    {formatearMoneda(totales.creditos_ma)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-yellow-100">
                    {formatearMoneda(totales.creditos_em)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-yellow-200">
                    {formatearMoneda(totales.creditos_total)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-purple-100">
                    {formatearMoneda(totales.contracredito_ma)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-purple-100">
                    {formatearMoneda(totales.contracredito_em)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold bg-purple-200">
                    {formatearMoneda(totales.contracredito_total)}
                  </td>
                  <td className="px-1 py-1 border text-right text-[10px] font-bold">
                    {formatearMoneda(totales.apropiacion_final)}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        
        {registros.length > 10 && (
          <div className="mt-2 text-xs text-gray-500 text-center">
            Mostrando 10 de {registros.length} registros en la vista previa.
            El reporte Excel/PDF incluirá todos los registros con totales completos.
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default ModificacionesGastos