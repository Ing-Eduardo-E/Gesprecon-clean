/**
 * Componente para mostrar el cronograma de pagos generado automáticamente
 * Tabla detallada con cuotas, fechas, valores y validaciones
 * Permite edición de fechas por parte del usuario
 */

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Calculator, Edit3, Check, X } from 'lucide-react'
import { 
  formatearFechaColombiana, 
  convertirDeFormatoISO,
  obtenerInfoDia 
} from '@/utils/fechas.utils'

// Función para formatear valores en pesos colombianos
const formatearValorColombiano = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(valor)
}

// Interfaz para elementos del cronograma
export interface ElementoCronograma {
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  concepto: string
  descripcion: string
  porcentaje: number
}

interface CronogramDisplayProps {
  cronogramaGenerado: ElementoCronograma[]
  valorContrato: number
  fechaContrato?: string
  onCronogramaChange?: (cronograma: ElementoCronograma[]) => void
  esNomina?: boolean // Nueva prop para identificar RPs de nómina
  permiteEdicion?: boolean // Nueva prop para permitir edición forzada (ej: en BORRADOR)
}

export const CronogramDisplay: React.FC<CronogramDisplayProps> = ({
  cronogramaGenerado,
  valorContrato,
  fechaContrato,
  onCronogramaChange,
  esNomina = false,
  permiteEdicion = true // Por defecto, permite edición
}) => {
  const [cronogramaLocal, setCronogramaLocal] = useState<ElementoCronograma[]>(cronogramaGenerado)
  const [filaEditando, setFilaEditando] = useState<number | null>(null)
  const [fechaTemporal, setFechaTemporal] = useState<string>('')

  // Sincronizar con el cronograma externo cuando cambie
  useEffect(() => {
    setCronogramaLocal(cronogramaGenerado)
  }, [cronogramaGenerado])

  // Manejar inicio de edición
  const iniciarEdicion = (index: number) => {
    setFilaEditando(index)
    setFechaTemporal(cronogramaLocal[index].fecha_pago)
  }

  // Manejar cancelación de edición
  const cancelarEdicion = () => {
    setFilaEditando(null)
    setFechaTemporal('')
  }

  // Manejar confirmación de edición
  const confirmarEdicion = (index: number) => {
    // Validar que la fecha sea válida
    if (!fechaTemporal) {
      alert('Por favor seleccione una fecha válida')
      return
    }
    
    const cronogramaActualizado = [...cronogramaLocal]
    cronogramaActualizado[index] = {
      ...cronogramaActualizado[index],
      fecha_pago: fechaTemporal // fechaTemporal ya está en formato ISO (yyyy-MM-dd)
    }
    
    setCronogramaLocal(cronogramaActualizado)
    setFilaEditando(null)
    setFechaTemporal('')
    
    // Notificar cambio al componente padre
    if (onCronogramaChange) {
      onCronogramaChange(cronogramaActualizado)
    }
  }

  // Formatear fecha para mostrar con indicación de festivo
  const formatearFechaConFestivo = (fecha: string) => {
    const infoFestivo = obtenerInfoDia(fecha)
    try {
      const fechaFormateada = formatearFechaColombiana(fecha)
      return { fechaFormateada, infoFestivo }
    } catch {
      return { fechaFormateada: convertirDeFormatoISO(fecha), infoFestivo: { nombre: '', numero: 0, esFinDeSemana: false } }
    }
  }

  if (cronogramaLocal.length === 0) {
    return null
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Calculator className="h-4 w-4" />
          6. Cronograma de Pagos (Generado Automáticamente)
        </CardTitle>
        <div className="text-xs text-gray-600 mt-1">
          {fechaContrato ? (
            <>
              📅 Fechas calculadas a partir del contrato: {formatearFechaColombiana(fechaContrato)}
              <br />
              💡 Haz clic en el ícono de edición para modificar fechas específicas
              <br />
              🎉 Los días festivos y fines de semana se marcan con colores especiales
            </>
          ) : (
            <div className="bg-amber-50 border border-amber-200 rounded p-2 mt-2">
              ⚠️ <strong>Fecha del contrato no establecida</strong>
              <br />
              Las fechas se calculan desde hoy. Establece la fecha del contrato en la sección anterior para cálculos precisos.
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {/* Alerta de múltiples vigencias */}
        {(() => {
          const vigencias = Array.from(new Set(cronogramaLocal.map(cuota => new Date(cuota.fecha_pago).getFullYear())))
          const tieneMultiplesVigencias = vigencias.length > 1
          
          if (tieneMultiplesVigencias) {
            return (
              <div className="mb-4 p-3 bg-orange-50 border border-orange-200 rounded-md">
                <div className="flex items-start gap-2">
                  <div className="text-orange-600">⚠️</div>
                  <div>
                    <p className="text-sm font-medium text-orange-800">
                      Cronograma Plurianual Detectado
                    </p>
                    <p className="text-xs text-orange-700 mt-1">
                      Este cronograma se extiende por múltiples vigencias: <strong>{vigencias.join(', ')}</strong>
                      <br />
                      Verifique que el presupuesto esté disponible para todas las vigencias involucradas.
                      <br />
                      💡 Puede ajustar las fechas manualmente haciendo clic en el ícono de edición.
                    </p>
                  </div>
                </div>
              </div>
            )
          }
          return null
        })()}
        
        {/* Aviso para pagos de nómina */}
        {esNomina && !permiteEdicion && (
          <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
            <div className="flex items-start gap-2">
              <div className="text-amber-600 mt-0.5">🔒</div>
              <div className="text-sm">
                <p className="font-medium text-amber-800">Cronograma de Nómina (No Editable)</p>
                <p className="text-amber-700 mt-1">
                  Las fechas de pago de nómina están fijadas según la normativa laboral colombiana 
                  y no pueden ser modificadas manualmente. Estas fechas se calculan automáticamente 
                  para garantizar el cumplimiento de los plazos legales de pago.
                </p>
              </div>
            </div>
          </div>
        )}
        
        {/* Aviso de edición habilitada en BORRADOR */}
        {esNomina && permiteEdicion && (
          <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-start gap-2">
              <div className="text-blue-600 mt-0.5">✏️</div>
              <div className="text-sm">
                <p className="font-medium text-blue-800">Cronograma de Nómina (Editable en BORRADOR)</p>
                <p className="text-blue-700 mt-1">
                  Este RP está en estado BORRADOR, por lo que puedes modificar manualmente las fechas del cronograma.
                  Una vez expedido el RP, las fechas quedarán fijas según la normativa laboral.
                </p>
              </div>
            </div>
          </div>
        )}

        <div className="border rounded-lg overflow-hidden">
          <table className="w-full text-sm border-collapse">
            <thead className="bg-gray-50 border-b">
              <tr>
                <th className="px-1.5 py-0.5 text-left text-[11px] font-medium text-gray-700">Cuota</th>
                <th className="px-1.5 py-0.5 text-left text-[11px] font-medium text-gray-700">Concepto</th>
                <th className="px-1.5 py-0.5 text-left text-[11px] font-medium text-gray-700">Fecha</th>
                <th className="px-1.5 py-0.5 text-right text-[11px] font-medium text-gray-700">Valor</th>
                <th className="px-1.5 py-0.5 text-right text-[11px] font-medium text-gray-700">%</th>
                <th className="px-1.5 py-0.5 text-center text-[11px] font-medium text-gray-700 w-16">Editar</th>
              </tr>
            </thead>
            <tbody className="bg-white">
              {cronogramaLocal.map((cuota, index) => {
                const { fechaFormateada, infoFestivo } = formatearFechaConFestivo(cuota.fecha_pago)
                
                return (
                  <tr key={index} className="border-b hover:bg-gray-50">
                    <td className="px-1.5 py-0.5 text-left text-[11px]">
                      {cuota.numero_cuota === 0 ? 'Anticipo' : cuota.numero_cuota}
                    </td>
                    <td className="px-1.5 py-0.5 text-left text-[11px]">{cuota.descripcion}</td>
                    <td className="px-1.5 py-0.5 text-left text-[11px]">
                      {filaEditando === index ? (
                        <div className="flex items-center gap-2">
                          <Input
                            type="date"
                            value={fechaTemporal}
                            onChange={(e) => setFechaTemporal(e.target.value)}
                            className="w-40 h-8 text-xs"
                            title="Formato: dd-MM-yyyy (mostrado como yyyy-MM-dd en el selector)"
                          />
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => confirmarEdicion(index)}
                            className="h-8 w-8 p-0"
                          >
                            <Check className="h-3 w-3 text-green-600" />
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={cancelarEdicion}
                            className="h-8 w-8 p-0"
                          >
                            <X className="h-3 w-3 text-red-600" />
                          </Button>
                        </div>
                      ) : (
                        <div className="flex items-center gap-2">
                          <span className={`font-medium ${
                            infoFestivo.esFinDeSemana ? 'text-blue-600' : 'text-gray-900'
                          }`}>
                            {fechaFormateada}
                          </span>
                          {infoFestivo.esFinDeSemana && (
                            <span className="text-xs px-1.5 py-0.5 rounded-full bg-blue-100 text-blue-700">
                              {infoFestivo.numero === 0 ? '📅 Dom' : '📅 Sáb'}
                            </span>
                          )}
                        </div>
                      )}
                    </td>
                    <td className="px-1.5 py-0.5 text-right text-[11px] font-medium">
                      {formatearValorColombiano(cuota.valor_cuota)}
                    </td>
                    <td className="px-1.5 py-0.5 text-right text-[11px]">
                      {Number(cuota.porcentaje).toFixed(1)}%
                    </td>
                    <td className="px-1.5 py-0.5 text-center text-[11px]">
                      {filaEditando !== index && permiteEdicion && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => iniciarEdicion(index)}
                          className="h-6 w-6 p-0 hover:bg-blue-50"
                          title="Editar fecha de pago"
                        >
                          <Edit3 className="h-3 w-3 text-blue-600" />
                        </Button>
                      )}
                      {!permiteEdicion && (
                        <span 
                          className="inline-flex items-center justify-center w-6 h-6 text-xs text-gray-400"
                          title="Las fechas no se pueden modificar (RP expedido)"
                        >
                          🔒
                        </span>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
            <tfoot>
              <tr className="border-t font-medium bg-gray-50">
                <td colSpan={3} className="px-1.5 py-0.5 text-left text-[11px] font-medium">TOTAL</td>
                <td className="px-1.5 py-0.5 text-right text-[11px] font-medium">
                  {formatearValorColombiano(valorContrato)}
                </td>
                <td className="px-1.5 py-0.5 text-right text-[11px] font-medium">100.0%</td>
                <td className="px-1.5 py-0.5"></td>
              </tr>
            </tfoot>
          </table>
        </div>
        
        {/* Leyenda de colores para días festivos */}
        <div className="mt-4 p-3 bg-gray-50 rounded-lg">
          <div className="text-xs font-medium text-gray-700 mb-2">📋 Leyenda de Fechas:</div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 bg-gray-900 rounded-full"></span>
              <span>Días hábiles normales</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 bg-blue-600 rounded-full"></span>
              <span>Fines de semana (📅 Sáb/Dom)</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 bg-red-600 rounded-full"></span>
              <span>Días festivos oficiales (🎉 Festivo)</span>
            </div>
          </div>
          <div className="text-xs text-gray-600 mt-2">
            💡 <strong>Nota:</strong> Los pagos que caigan en días no hábiles generalmente se procesan el siguiente día hábil. 
            Considera ajustar las fechas si es necesario para cumplir con los plazos contractuales.
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export default CronogramDisplay
