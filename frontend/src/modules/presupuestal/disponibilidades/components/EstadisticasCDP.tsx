import React, { memo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { FileText, CheckCircle, XCircle, Clock, DollarSign } from 'lucide-react'
import { EstadoCDP } from '../types/cdp.types'
import { cn } from '@/lib/theme'

/** Formatea un valor numerico como moneda COP */
const formatearValor = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(valor)
}

interface EstadisticasCDPProps {
  estadisticas: {
    totalCDPs: number
    anulados: number
    sinComprometer: number
    comprometidos: number
    valorTotalActivos: number
    usandoLogicaRobusta: boolean
  }
  estadisticasCorregidas?: {
    valor_total_activos: number
    por_estado?: {
      [key: string]: {
        cantidad: number
        valor: number
      }
    }
  } | null
  loadingEstadisticas: boolean
  onFiltrarPorEstado?: (estado: EstadoCDP | 'ALL') => void
  estadoActual?: EstadoCDP | 'ALL'
}

const EstadisticasCDP: React.FC<EstadisticasCDPProps> = ({
  estadisticas,
  estadisticasCorregidas,
  loadingEstadisticas,
  onFiltrarPorEstado,
  estadoActual = 'ALL'
}) => {

  // Calcular estadísticas por estado
  const porEstado = estadisticasCorregidas?.por_estado || {}

  const elaborados = porEstado[EstadoCDP.ELABORADO]?.cantidad || estadisticas.sinComprometer
  const certificados = porEstado[EstadoCDP.CERTIFICADO]?.cantidad || estadisticas.comprometidos
  const anulados = porEstado[EstadoCDP.ANULADO]?.cantidad || estadisticas.anulados
  const expirados = porEstado[EstadoCDP.EXPIRADO]?.cantidad || 0

  // Manejar tanto 'valor' como 'valor_total' del backend (pueden venir en diferentes formatos)
  const getValor = (estadoPorEstado: { valor?: number; valor_total?: number } | undefined) => {
    if (!estadoPorEstado) return 0
    const val = estadoPorEstado.valor || estadoPorEstado.valor_total
    return Number(val) || 0
  }

  const valorElaborados = getValor(porEstado[EstadoCDP.ELABORADO])
  const valorCertificados = getValor(porEstado[EstadoCDP.CERTIFICADO])
  const valorAnulados = getValor(porEstado[EstadoCDP.ANULADO])
  const valorExpirados = getValor(porEstado[EstadoCDP.EXPIRADO])

  const handleCardClick = (estado: EstadoCDP | 'ALL') => {
    if (onFiltrarPorEstado) {
      onFiltrarPorEstado(estado)
    }
  }

  const isActive = (estado: EstadoCDP | 'ALL') => estadoActual === estado

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
      {/* Total CDPs */}
      <Card
        className={cn(
          'cursor-pointer transition-all hover:shadow-md hover:scale-105 bg-pres-bg-card border-pres-border',
          isActive('ALL') && 'ring-2 ring-blue-500 bg-blue-50 dark:bg-blue-900/20'
        )}
        onClick={() => handleCardClick('ALL')}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <FileText className="h-3 w-3" />
            Total CDPs
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-blue-600">
            {estadisticas.totalCDPs}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            Todos los estados
          </p>
        </CardContent>
      </Card>

      {/* CDPs Elaborados */}
      <Card
        className={cn(
          'cursor-pointer transition-all hover:shadow-md hover:scale-105 bg-pres-bg-card border-pres-border',
          isActive(EstadoCDP.ELABORADO) && 'ring-2 ring-yellow-500 bg-yellow-50 dark:bg-yellow-900/20'
        )}
        onClick={() => handleCardClick(EstadoCDP.ELABORADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <Clock className="h-3 w-3" />
            Elaborados
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-yellow-600">
            {elaborados}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {formatearValor(valorElaborados)}
          </p>
        </CardContent>
      </Card>

      {/* CDPs Certificados */}
      <Card
        className={cn(
          'cursor-pointer transition-all hover:shadow-md hover:scale-105 bg-pres-bg-card border-pres-border',
          isActive(EstadoCDP.CERTIFICADO) && 'ring-2 ring-green-500 bg-green-50 dark:bg-green-900/20'
        )}
        onClick={() => handleCardClick(EstadoCDP.CERTIFICADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <CheckCircle className="h-3 w-3" />
            Certificados
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-green-600">
            {certificados}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {formatearValor(valorCertificados)}
          </p>
        </CardContent>
      </Card>

      {/* CDPs Anulados */}
      <Card
        className={cn(
          'cursor-pointer transition-all hover:shadow-md hover:scale-105 bg-pres-bg-card border-pres-border',
          isActive(EstadoCDP.ANULADO) && 'ring-2 ring-red-500 bg-red-50 dark:bg-red-900/20'
        )}
        onClick={() => handleCardClick(EstadoCDP.ANULADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <XCircle className="h-3 w-3" />
            Anulados
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-red-600">
            {anulados}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {formatearValor(valorAnulados)}
          </p>
        </CardContent>
      </Card>

      {/* CDPs Expirados */}
      <Card
        className={cn(
          'cursor-pointer transition-all hover:shadow-md hover:scale-105 bg-pres-bg-card border-pres-border',
          isActive(EstadoCDP.EXPIRADO) && 'ring-2 ring-gray-500 bg-gray-50 dark:bg-gray-900/20'
        )}
        onClick={() => handleCardClick(EstadoCDP.EXPIRADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <Clock className="h-3 w-3" />
            Expirados
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-pres-text-secondary">
            {expirados}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {formatearValor(valorExpirados)}
          </p>
        </CardContent>
      </Card>

      {/* Valor Total Activos */}
      <Card className="bg-gradient-to-br from-blue-50 to-indigo-50 dark:from-blue-900/30 dark:to-indigo-900/30 border-blue-200 dark:border-blue-700 transition-colors">
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-blue-700 dark:text-blue-300 flex items-center gap-1 transition-colors">
            <DollarSign className="h-3 w-3" />
            Valor Total Activos
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="flex items-center space-x-2">
            <div className="text-lg font-bold text-blue-700 dark:text-blue-300 transition-colors">
              {loadingEstadisticas ? (
                <span className="animate-pulse">Calculando...</span>
              ) : (
                formatearValor(estadisticasCorregidas?.valor_total_activos ?? estadisticas.valorTotalActivos)
              )}
            </div>
            {estadisticasCorregidas && (
              <span className="text-xs bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-300 px-2 py-0.5 rounded-full font-medium transition-colors">
                ✓
              </span>
            )}
          </div>
          <p className="text-xs text-blue-600 dark:text-blue-400 mt-1 transition-colors">
            {estadisticasCorregidas ? 'Multirrubro + Detallados' : 'Elaborados + Certificados'}
          </p>
          {!estadisticasCorregidas && !loadingEstadisticas && (
            <p className="text-xs text-orange-600 dark:text-orange-400 mt-1 flex items-center gap-1 transition-colors">
              <span>⚠️</span>
              <span>Cálculo básico</span>
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default memo(EstadisticasCDP)