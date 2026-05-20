/**
 * Vista detallada de un período contable
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Edit,
  X,
  Calendar,
  User,
  DollarSign,
  ArrowLeft,
  Download,
  Printer,
  FileText,
  CheckCircle,
  Lock,
  Unlock,
  AlertTriangle
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { formatISODate } from '@/utils/dateUtils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface PeriodoContable extends Record<string, unknown> {
  id: string
  nombre: string
  fecha_inicio: string
  fecha_fin: string
  estado: 'ABIERTO' | 'CERRADO' | 'BLOQUEADO'
  descripcion: string
  creado_por?: string
  fecha_creacion?: string
  total_asientos: number
  total_debitos: number
  total_creditos: number
  fecha_cierre?: string
  cerrado_por?: string
  motivo_cierre?: string
}

interface PeriodoContableViewProps {
  periodo: PeriodoContable
  onEdit?: (periodo: PeriodoContable) => void
  onClose?: () => void
  onPrint?: () => void
  onExport?: () => void
  onClosePeriod?: (periodo: PeriodoContable) => void
  onOpenPeriod?: (periodo: PeriodoContable) => void
  soloLectura?: boolean
  className?: string
}

const PeriodoContableView: React.FC<PeriodoContableViewProps> = ({
  periodo,
  onEdit,
  onClose,
  onPrint,
  onExport,
  onClosePeriod,
  onOpenPeriod,
  soloLectura = false,
  className
}) => {
  const getEstadoColor = (estado: string) => {
    switch (estado) {
      case 'ABIERTO':
        return 'bg-green-100 text-green-800'
      case 'CERRADO':
        return 'bg-blue-100 text-blue-800'
      case 'BLOQUEADO':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const getEstadoIcon = (estado: string) => {
    switch (estado) {
      case 'ABIERTO':
        return <Unlock className="h-4 w-4" />
      case 'CERRADO':
        return <CheckCircle className="h-4 w-4" />
      case 'BLOQUEADO':
        return <Lock className="h-4 w-4" />
      default:
        return null
    }
  }

  const estaBalanceado = Math.abs(periodo.total_debitos - periodo.total_creditos) < 0.01
  const diasPeriodo = Math.ceil(
    (new Date(periodo.fecha_fin).getTime() - new Date(periodo.fecha_inicio).getTime()) / (1000 * 60 * 60 * 24)
  )

  return (
    <div className={cn('space-y-6', className)}>
      {/* Header con acciones */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button
                variant="outline"
                size="sm"
                onClick={onClose}
              >
                <ArrowLeft className="h-4 w-4 mr-2" />
                Volver
              </Button>
              
              <div>
                <CardTitle className="text-xl flex items-center space-x-2">
                  <span>{periodo.nombre}</span>
                  <Badge className={cn('text-xs', getEstadoColor(periodo.estado))}>
                    {getEstadoIcon(periodo.estado)}
                    <span className="ml-1">{periodo.estado}</span>
                  </Badge>
                </CardTitle>
                <p className="text-sm text-gray-600 mt-1">
                  Período de {diasPeriodo} días
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-2">
              {onPrint && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onPrint}
                >
                  <Printer className="h-4 w-4 mr-2" />
                  Imprimir
                </Button>
              )}
              
              {onExport && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onExport}
                >
                  <Download className="h-4 w-4 mr-2" />
                  Exportar
                </Button>
              )}
              
              {periodo.estado === 'ABIERTO' && onClosePeriod && !soloLectura && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => onClosePeriod(periodo)}
                  className="text-red-600 hover:text-red-800"
                >
                  <Lock className="h-4 w-4 mr-2" />
                  Cerrar Período
                </Button>
              )}
              
              {periodo.estado === 'CERRADO' && onOpenPeriod && !soloLectura && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => onOpenPeriod(periodo)}
                  className="text-green-600 hover:text-green-800"
                >
                  <Unlock className="h-4 w-4 mr-2" />
                  Abrir Período
                </Button>
              )}
              
              {onEdit && !soloLectura && periodo.estado === 'ABIERTO' && (
                <Button
                  size="sm"
                  onClick={() => onEdit(periodo)}
                >
                  <Edit className="h-4 w-4 mr-2" />
                  Editar
                </Button>
              )}
              
              {onClose && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onClose}
                >
                  <X className="h-4 w-4" />
                </Button>
              )}
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* Información principal del período */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Información General</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Estado:</span>
              <div className="flex items-center space-x-2">
                {getEstadoIcon(periodo.estado)}
                <Badge className={cn('text-xs', getEstadoColor(periodo.estado))}>
                  {periodo.estado}
                </Badge>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Fecha Inicio:</span>
              <div className="flex items-center space-x-2">
                <Calendar className="h-4 w-4 text-gray-500" />
                <span className="text-sm">
                  {formatISODate(periodo.fecha_inicio, {
                    weekday: 'long',
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric'
                  })}
                </span>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Fecha Fin:</span>
              <div className="flex items-center space-x-2">
                <Calendar className="h-4 w-4 text-gray-500" />
                <span className="text-sm">
                  {formatISODate(periodo.fecha_fin, {
                    weekday: 'long',
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric'
                  })}
                </span>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Duración:</span>
              <span className="text-sm font-medium">
                {diasPeriodo} días
              </span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Creado por:</span>
              <div className="flex items-center space-x-2">
                <User className="h-4 w-4 text-gray-500" />
                <span className="text-sm">{periodo.creado_por || 'N/A'}</span>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Fecha de Creación:</span>
              <span className="text-sm">
                {periodo.fecha_creacion 
                  ? formatISODate(periodo.fecha_creacion)
                  : 'N/A'
                }
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Descripción</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-700">
              {periodo.descripcion || 'Sin descripción'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Información de cierre (si aplica) */}
      {(periodo.estado === 'CERRADO' || periodo.estado === 'BLOQUEADO') && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center space-x-2">
              <Lock className="h-5 w-5" />
              <span>Información de Cierre</span>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-600">Fecha de Cierre:</span>
                <div className="flex items-center space-x-2">
                  <Calendar className="h-4 w-4 text-gray-500" />
                  <span className="text-sm">
                    {periodo.fecha_cierre 
                      ? formatISODate(periodo.fecha_cierre)
                      : 'N/A'
                    }
                  </span>
                </div>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-600">Cerrado por:</span>
                <div className="flex items-center space-x-2">
                  <User className="h-4 w-4 text-gray-500" />
                  <span className="text-sm">{periodo.cerrado_por || 'N/A'}</span>
                </div>
              </div>
            </div>
            
            {periodo.motivo_cierre && (
              <div className="mt-4">
                <span className="text-sm font-medium text-gray-600">Motivo de Cierre:</span>
                <p className="text-sm text-gray-700 mt-1">{periodo.motivo_cierre}</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Resumen de totales */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Resumen de Movimientos</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-4 gap-4">
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-sm text-gray-600 mb-2">Total Asientos</div>
              <div className="flex items-center justify-center space-x-2">
                <FileText className="h-5 w-5 text-gray-600" />
                <span className="text-xl font-bold text-gray-600">
                  {periodo.total_asientos.toLocaleString('es-CO')}
                </span>
              </div>
            </div>
            
            <div className="text-center p-4 bg-blue-50 rounded-lg">
              <div className="text-sm text-gray-600 mb-2">Total Débitos</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className="h-5 w-5 text-blue-600" />
                <span className="text-xl font-bold text-blue-600">
                  ${periodo.total_debitos.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
            
            <div className="text-center p-4 bg-red-50 rounded-lg">
              <div className="text-sm text-gray-600 mb-2">Total Créditos</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className="h-5 w-5 text-red-600" />
                <span className="text-xl font-bold text-red-600">
                  ${periodo.total_creditos.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
            
            <div className={cn(
              'text-center p-4 rounded-lg',
              estaBalanceado ? 'bg-green-50' : 'bg-yellow-50'
            )}>
              <div className="text-sm text-gray-600 mb-2">Balance</div>
              <div className="flex items-center justify-center space-x-2">
                {estaBalanceado ? (
                  <CheckCircle className="h-5 w-5 text-green-600" />
                ) : (
                  <AlertTriangle className="h-5 w-5 text-yellow-600" />
                )}
                <span className={cn(
                  'text-xl font-bold',
                  estaBalanceado ? 'text-green-600' : 'text-yellow-600'
                )}>
                  {estaBalanceado ? 'BALANCEADO' : 'DESBALANCEADO'}
                </span>
              </div>
              {!estaBalanceado && (
                <p className="text-xs text-yellow-700 mt-2">
                  Diferencia: ${Math.abs(periodo.total_debitos - periodo.total_creditos).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </p>
              )}
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default PeriodoContableView