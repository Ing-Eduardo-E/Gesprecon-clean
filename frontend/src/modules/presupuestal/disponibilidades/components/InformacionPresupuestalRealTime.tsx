/**
 * Componente para mostrar información presupuestal en tiempo real
 * Consulta y muestra el saldo disponible del rubro seleccionado
 */

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { AlertCircle, CheckCircle, RefreshCw, Wallet } from 'lucide-react'
import { DisponibilidadService, type SaldoDisponibilidad, type VerificacionDisponibilidad } from '../services/disponibilidadService'

interface InformacionPresupuestalProps {
  rubroId?: number
  valorSolicitado?: number
  onDisponibilidadChange?: (disponible: boolean, mensaje: string) => void
  className?: string
}

const InformacionPresupuestalRealTime: React.FC<InformacionPresupuestalProps> = ({
  rubroId,
  valorSolicitado,
  onDisponibilidadChange,
  className = ""
}) => {
  const [saldoInfo, setSaldoInfo] = useState<SaldoDisponibilidad | null>(null)
  const [verificacion, setVerificacion] = useState<VerificacionDisponibilidad | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Consultar saldo del rubro cuando cambia el rubroId
  useEffect(() => {
    if (!rubroId) {
      setSaldoInfo(null)
      setVerificacion(null)
      setError(null)
      return
    }

    consultarSaldo()
  }, [rubroId])

  // Verificar disponibilidad cuando cambia el valor solicitado
  useEffect(() => {
    if (!rubroId || !valorSolicitado || valorSolicitado <= 0) {
      setVerificacion(null)
      onDisponibilidadChange?.(true, '')
      return
    }

    verificarDisponibilidad()
  }, [valorSolicitado, rubroId])

  const consultarSaldo = async () => {
    if (!rubroId) return

    setLoading(true)
    setError(null)

    try {
      const saldo = await DisponibilidadService.consultarSaldoRubro(rubroId)
      setSaldoInfo(saldo)
    } catch (err: unknown) {
      const error = err as { response?: { data?: { error?: string } } }
      setError(error.response?.data?.error || 'Error al consultar saldo del rubro')
      setSaldoInfo(null)
    } finally {
      setLoading(false)
    }
  }

  const verificarDisponibilidad = async () => {
    if (!rubroId || !valorSolicitado || valorSolicitado <= 0) return

    try {
      const verif = await DisponibilidadService.verificarDisponibilidadCDP(rubroId, valorSolicitado)
      setVerificacion(verif)
      onDisponibilidadChange?.(
        verif.verificacion.disponible,
        verif.verificacion.mensaje
      )
    } catch (err: unknown) {
      const error = err as { response?: { data?: { error?: string } } }
      const errorMsg = error.response?.data?.error || 'Error al verificar disponibilidad'
      setError(errorMsg)
      onDisponibilidadChange?.(false, errorMsg)
    }
  }

  const obtenerColorSaldo = (saldo: number, total: number) => {
    const porcentaje = (saldo / total) * 100
    return DisponibilidadService.obtenerColorDisponibilidad(porcentaje)
  }

  const formatearMoneda = (valor: number) => {
    return DisponibilidadService.formatearMoneda(valor)
  }

  if (!rubroId) {
    return (
      <Card className={className}>
        <CardContent className="pt-6">
          <div className="flex items-center justify-center py-8 text-muted-foreground">
            <Wallet className="h-8 w-8 mr-2" />
            <p>Seleccione un rubro presupuestal para ver la disponibilidad</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (loading) {
    return (
      <Card className={className}>
        <CardContent className="pt-6">
          <div className="flex items-center justify-center py-8">
            <RefreshCw className="h-6 w-6 animate-spin mr-2" />
            <p>Consultando disponibilidad presupuestal...</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className={`${className} border-red-200`}>
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center text-red-600">
              <AlertCircle className="h-5 w-5 mr-2" />
              <p>{error}</p>
            </div>
            <Button variant="outline" size="sm" onClick={consultarSaldo}>
              <RefreshCw className="h-4 w-4 mr-1" />
              Reintentar
            </Button>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (!saldoInfo) return null

  const colorSaldo = obtenerColorSaldo(saldoInfo.saldo_actual.disponible, saldoInfo.rubro.presupuesto_actual)

  return (
    <Card className={className}>
      <CardHeader className="pb-4">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-lg">Disponibilidad Presupuestal</CardTitle>
            <CardDescription>
              {saldoInfo.rubro.codigo_completo} - {saldoInfo.rubro.nombre_cuenta}
            </CardDescription>
          </div>
          <Button variant="ghost" size="sm" onClick={consultarSaldo}>
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Resumen del Rubro */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <p className="text-xs text-muted-foreground">Presupuesto Inicial</p>
            <p className="font-semibold text-sm">{formatearMoneda(saldoInfo.rubro.presupuesto_inicial)}</p>
          </div>
          <div className="text-center">
            <p className="text-xs text-muted-foreground">Presupuesto Actual</p>
            <p className="font-semibold text-sm">{formatearMoneda(saldoInfo.rubro.presupuesto_actual)}</p>
          </div>
          <div className="text-center">
            <p className="text-xs text-muted-foreground">Ejecutado</p>
            <p className="font-semibold text-sm text-orange-600">{formatearMoneda(saldoInfo.rubro.ejecutado)}</p>
          </div>
          <div className="text-center">
            <p className="text-xs text-muted-foreground">Comprometido (CDPs)</p>
            <p className="font-semibold text-sm text-blue-600">{formatearMoneda(saldoInfo.compromisos.total_comprometido)}</p>
          </div>
        </div>

        <Separator />

        {/* Saldo Disponible */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            {saldoInfo.saldo_actual.disponible_positivo ? (
              <CheckCircle className="h-5 w-5 text-green-600" />
            ) : (
              <AlertCircle className="h-5 w-5 text-red-600" />
            )}
            <div>
              <p className="font-semibold">Saldo Disponible</p>
              <p className={`text-lg font-bold ${colorSaldo.className.split(' ')[0]}`}>
                {formatearMoneda(saldoInfo.saldo_actual.disponible)}
              </p>
            </div>
          </div>
          <div className="text-right">
            <Badge className={colorSaldo.className}>
              {Number(saldoInfo.saldo_actual.porcentaje_disponible || 0).toFixed(1)}%
            </Badge>
            <p className="text-xs text-muted-foreground mt-1">
              {colorSaldo.descripcion}
            </p>
          </div>
        </div>

        {/* CDPs Vigentes */}
        {saldoInfo.compromisos.cdps_vigentes.cantidad > 0 && (
          <>
            <Separator />
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="font-medium text-sm">CDPs Vigentes</p>
                <Badge variant="outline">
                  {saldoInfo.compromisos.cdps_vigentes.cantidad} activos
                </Badge>
              </div>
              
              <div className="space-y-2 max-h-32 overflow-y-auto">
                {saldoInfo.compromisos.cdps_vigentes.detalle.slice(0, 3).map((cdp, index) => (
                  <div key={index} className="flex items-center justify-between text-xs bg-gray-50 p-2 rounded">
                    <div>
                      <p className="font-medium">{cdp.numero_cdp}</p>
                      <p className="text-muted-foreground truncate max-w-48">
                        {cdp.objeto_gasto}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-medium">{formatearMoneda(cdp.valor)}</p>
                      <p className="text-muted-foreground">
                        {cdp.dias_restantes > 0 ? `${cdp.dias_restantes} días` : 'Vencido'}
                      </p>
                    </div>
                  </div>
                ))}
                
                {saldoInfo.compromisos.cdps_vigentes.detalle.length > 3 && (
                  <p className="text-xs text-muted-foreground text-center">
                    +{saldoInfo.compromisos.cdps_vigentes.detalle.length - 3} CDPs más
                  </p>
                )}
              </div>
            </div>
          </>
        )}

        {/* Verificación de Disponibilidad */}
        {verificacion && valorSolicitado && valorSolicitado > 0 && (
          <>
            <Separator />
            <div className={`p-3 rounded-lg border ${
              verificacion.verificacion.disponible 
                ? 'bg-green-50 border-green-200' 
                : 'bg-red-50 border-red-200'
            }`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  {verificacion.verificacion.disponible ? (
                    <CheckCircle className="h-4 w-4 text-green-600" />
                  ) : (
                    <AlertCircle className="h-4 w-4 text-red-600" />
                  )}
                  <div>
                    <p className="font-medium text-sm">Verificación de Disponibilidad</p>
                    <p className="text-xs text-muted-foreground">
                      Para: {formatearMoneda(verificacion.verificacion.valor_solicitado)}
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <p className={`text-sm font-medium ${
                    verificacion.verificacion.disponible ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {verificacion.verificacion.disponible ? '✓ Disponible' : '✗ Insuficiente'}
                  </p>
                  {verificacion.verificacion.diferencia !== 0 && (
                    <p className="text-xs text-muted-foreground">
                      {verificacion.verificacion.disponible ? 'Saldo restante: ' : 'Faltante: '}
                      {formatearMoneda(Math.abs(verificacion.verificacion.diferencia))}
                    </p>
                  )}
                </div>
              </div>
              <p className="text-xs mt-2 text-muted-foreground">
                {verificacion.verificacion.mensaje}
              </p>
            </div>
          </>
        )}

        {/* Timestamp */}
        <div className="text-xs text-muted-foreground text-center border-t pt-2">
          Última actualización: {new Date(saldoInfo.fecha_consulta).toLocaleString('es-CO')}
        </div>
      </CardContent>
    </Card>
  )
}

export default InformacionPresupuestalRealTime