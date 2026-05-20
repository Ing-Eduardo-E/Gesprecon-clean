/**
 * Componente: Reporte de RPs por Rubro
 * 
 * Muestra todos los RPs que afectan un rubro presupuestal específico
 * con su información completa y estadísticas.
 */
import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { formatISODate } from '@/utils/dateUtils'
import { Label } from '@/components/ui/label'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue 
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Loader2, Printer, FileSpreadsheet, Search, Calendar, FileCheck } from 'lucide-react'
import { useToast } from '@/hooks/use-toast'
import { cn } from '@/lib/utils'
import reportesService from '../services/reportesService'
import type { ReporteRPsPorRubro, RPRubro } from '../types/reportes.types'
import { logger } from '@/utils/logger'

interface Props {
  rubroId: number
  vigencia: number
  onClose?: () => void
}

export default function ReporteRPsPorRubro({ rubroId, vigencia, onClose }: Props) {
  const [reporte, setReporte] = useState<ReporteRPsPorRubro | null>(null)
  const [cargando, setCargando] = useState(false)
  const [exportando, setExportando] = useState(false)
  const [filtroEstado, setFiltroEstado] = useState<string>('todos')
  const [filtroTipoContrato, setFiltroTipoContrato] = useState<string>('todos')
  const [fechaDesde, setFechaDesde] = useState<string>('')
  const [fechaHasta, setFechaHasta] = useState<string>('')
  const { toast } = useToast()

  useEffect(() => {
    cargarReporte()
  }, [rubroId, vigencia])

  const cargarReporte = async () => {
    setCargando(true)
    try {
      const estado = filtroEstado === 'todos' ? undefined : filtroEstado
      const tipoContrato = filtroTipoContrato === 'todos' ? undefined : filtroTipoContrato
      const data = await reportesService.obtenerReporteRPsPorRubro(
        rubroId,
        vigencia,
        estado,
        tipoContrato,
        fechaDesde || undefined,
        fechaHasta || undefined
      )
      setReporte(data)
    } catch (error) {
      logger.error('Error cargando reporte:', error)
      toast({
        title: 'Error',
        description: 'No se pudo cargar el reporte de RPs',
        variant: 'destructive'
      })
    } finally {
      setCargando(false)
    }
  }

  const aplicarFiltros = () => {
    cargarReporte()
  }

  const limpiarFiltros = () => {
    setFiltroEstado('todos')
    setFiltroTipoContrato('todos')
    setFechaDesde('')
    setFechaHasta('')
  }

  const exportarExcel = async () => {
    if (!reporte) return
    setExportando(true)
    try {
      const estado = filtroEstado === 'todos' ? undefined : filtroEstado
      const tipoContrato = filtroTipoContrato === 'todos' ? undefined : filtroTipoContrato
      await reportesService.exportarRPsPorRubroExcel(
        rubroId,
        vigencia,
        estado,
        tipoContrato,
        fechaDesde || undefined,
        fechaHasta || undefined
      )
      toast({
        title: 'Éxito',
        description: 'Reporte exportado correctamente'
      })
    } catch (error) {
      logger.error('Error exportando:', error)
      toast({
        title: 'Error',
        description: 'No se pudo exportar el reporte',
        variant: 'destructive'
      })
    } finally {
      setExportando(false)
    }
  }

  const formatCurrency = (valor: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(valor)
  }

  const formatDate = (fecha: string | null) => {
    if (!fecha) return 'N/A'
    return formatISODate(fecha, {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }

  const getEstadoBadge = (estado: string) => {
    const config = {
      BORRADOR: { label: 'Borrador', className: 'bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300' },
      EXPEDIDO: { label: 'Expedido', className: 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300' },
      ANULADO: { label: 'Anulado', className: 'bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300' },
      EJECUTADO: { label: 'Ejecutado', className: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300' },
      PARCIALMENTE_EJECUTADO: { label: 'Parcial', className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/50 dark:text-yellow-300' }
    }
    const conf = config[estado as keyof typeof config] || config.BORRADOR
    return (
      <Badge className={cn('font-medium', conf.className)}>
        {conf.label}
      </Badge>
    )
  }

  const getTipoContratoBadge = (tipo: string | null) => {
    if (!tipo) {
      return (
        <Badge variant="outline" className="text-xs text-muted-foreground border-pres-border">
          Sin especificar
        </Badge>
      )
    }
    
    const tipoSimplificado = tipo.split('_').map(word => 
      word.charAt(0) + word.slice(1).toLowerCase()
    ).join(' ')
    
    return (
      <Badge variant="outline" className="text-xs border-pres-border text-pres-text-secondary">
        {tipoSimplificado}
      </Badge>
    )
  }

  if (cargando) {
    return (
      <div className="flex items-center justify-center p-12">
        <Loader2 className="h-8 w-8 animate-spin text-green-500 dark:text-green-400" />
      </div>
    )
  }

  if (!reporte) return null

  return (
    <Card className="w-full border-pres-border bg-pres-bg-card transition-colors">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-2xl font-bold text-pres-text flex items-center gap-2 transition-colors">
              <FileCheck className="h-6 w-6 text-green-600 dark:text-green-500" />
              {reporte.titulo}
            </CardTitle>
            <CardDescription className="mt-2 space-y-1">
              <div className="text-base font-semibold text-pres-text-secondary transition-colors">
                Rubro: {reporte.rubro.codigo_completo} - {reporte.rubro.nombre}
              </div>
              <div className="text-sm text-pres-text-secondary transition-colors">
                Vigencia Fiscal: {reporte.vigencia}
              </div>
            </CardDescription>
          </div>
          <div className="flex gap-2 print:hidden">
            <Button variant="outline" onClick={() => window.print()}>
              <Printer className="h-4 w-4 mr-2" />
              Imprimir
            </Button>
            <Button 
              variant="outline" 
              onClick={exportarExcel}
              disabled={exportando}
            >
              {exportando ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <FileSpreadsheet className="h-4 w-4 mr-2" />
              )}
              Excel
            </Button>
            {onClose && (
              <Button variant="outline" onClick={onClose}>
                Cerrar
              </Button>
            )}
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Información del Rubro */}
        <div className="grid grid-cols-4 gap-4 p-4 bg-pres-bg-inset rounded-lg border border-pres-border transition-colors">
          <div>
            <p className="text-xs text-pres-text-secondary transition-colors">Presupuesto Inicial</p>
            <p className="text-sm font-semibold text-pres-text transition-colors">
              {formatCurrency(reporte.rubro.presupuesto_inicial)}
            </p>
          </div>
          <div>
            <p className="text-xs text-pres-text-secondary transition-colors">Presupuesto Actual</p>
            <p className="text-sm font-semibold text-pres-text transition-colors">
              {formatCurrency(reporte.rubro.presupuesto_actual)}
            </p>
          </div>
          <div>
            <p className="text-xs text-pres-text-secondary transition-colors">Comprometido (CDPs)</p>
            <p className="text-sm font-semibold text-blue-700 dark:text-blue-400">
              {formatCurrency(reporte.rubro.comprometido_cdps)}
            </p>
          </div>
          <div>
            <p className="text-xs text-pres-text-secondary transition-colors">Comprometido (RPs)</p>
            <p className="text-sm font-semibold text-green-700 dark:text-green-400">
              {formatCurrency(reporte.rubro.comprometido_rps)}
            </p>
          </div>
        </div>

        {/* Estadísticas de RPs */}
        <div className="grid grid-cols-6 gap-4">
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-pres-text-secondary mb-1 transition-colors">Total RPs</p>
              <p className="text-2xl font-bold text-pres-text transition-colors">
                {reporte.estadisticas.cantidad_rps}
              </p>
            </CardContent>
          </Card>
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-pres-text-secondary mb-1 transition-colors">Valor Total</p>
              <p className="text-lg font-semibold text-pres-text transition-colors">
                {formatCurrency(reporte.estadisticas.valor_total)}
              </p>
            </CardContent>
          </Card>
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-green-600 dark:text-green-400 mb-1">Expedidos</p>
              <p className="text-lg font-semibold text-green-700 dark:text-green-400">
                {formatCurrency(reporte.estadisticas.valor_expedidos)}
              </p>
            </CardContent>
          </Card>
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-blue-600 dark:text-blue-400 mb-1">Borradores</p>
              <p className="text-lg font-semibold text-blue-700 dark:text-blue-400">
                {formatCurrency(reporte.estadisticas.valor_borradores)}
              </p>
            </CardContent>
          </Card>
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-yellow-600 dark:text-yellow-400 mb-1">Ejecutados</p>
              <p className="text-lg font-semibold text-yellow-700 dark:text-yellow-400">
                {formatCurrency(reporte.estadisticas.valor_ejecutados + reporte.estadisticas.valor_parcialmente_ejecutados)}
              </p>
            </CardContent>
          </Card>
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-red-600 dark:text-red-400 mb-1">Anulados</p>
              <p className="text-lg font-semibold text-red-700 dark:text-red-400">
                {formatCurrency(reporte.estadisticas.valor_anulados)}
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Filtros */}
        <Card className="print:hidden border-pres-border bg-pres-bg-card transition-colors">
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-semibold text-pres-text transition-colors">Filtros</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-5 gap-4">
              <div>
                <Label htmlFor="estado">Estado</Label>
                <Select value={filtroEstado} onValueChange={setFiltroEstado}>
                  <SelectTrigger id="estado">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="todos">Todos</SelectItem>
                    <SelectItem value="BORRADOR">Borrador</SelectItem>
                    <SelectItem value="EXPEDIDO">Expedido</SelectItem>
                    <SelectItem value="ANULADO">Anulado</SelectItem>
                    <SelectItem value="EJECUTADO">Ejecutado</SelectItem>
                    <SelectItem value="PARCIALMENTE_EJECUTADO">Parcialmente Ejecutado</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label htmlFor="tipo-contrato">Tipo Contrato</Label>
                <Select value={filtroTipoContrato} onValueChange={setFiltroTipoContrato}>
                  <SelectTrigger id="tipo-contrato">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="todos">Todos</SelectItem>
                    <SelectItem value="PRESTACION_SERVICIOS">Prestación Servicios</SelectItem>
                    <SelectItem value="OBRA_PUBLICA">Obra Pública</SelectItem>
                    <SelectItem value="SUMINISTRO">Suministro</SelectItem>
                    <SelectItem value="CONSULTORIA">Consultoría</SelectItem>
                    <SelectItem value="INTERADMINISTRATIVO">Interadministrativo</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label htmlFor="fecha-desde">Fecha Desde</Label>
                <Input
                  id="fecha-desde"
                  type="date"
                  value={fechaDesde}
                  onChange={(e) => setFechaDesde(e.target.value)}
                />
              </div>
              <div>
                <Label htmlFor="fecha-hasta">Fecha Hasta</Label>
                <Input
                  id="fecha-hasta"
                  type="date"
                  value={fechaHasta}
                  onChange={(e) => setFechaHasta(e.target.value)}
                />
              </div>
              <div className="flex items-end gap-2">
                <Button onClick={aplicarFiltros} className="flex-1 bg-green-600 hover:bg-green-700">
                  <Search className="h-4 w-4 mr-2" />
                  Aplicar
                </Button>
                <Button variant="outline" onClick={limpiarFiltros}>
                  Limpiar
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Tabla de RPs */}
        <div className="overflow-x-auto border border-pres-border rounded-lg transition-colors">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-pres-bg-inset border-b border-pres-border transition-colors">
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Número RP</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">F. Expedición</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">CDP</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Objeto Contractual</th>
                <th className="p-3 text-center font-semibold text-pres-text-secondary">Tipo Contrato</th>
                <th className="p-3 text-right font-semibold text-pres-text-secondary">Valor Total RP</th>
                <th className="p-3 text-right font-semibold text-pres-text-secondary">Valor Rubro</th>
                <th className="p-3 text-center font-semibold text-pres-text-secondary">Estado</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Beneficiario</th>
                <th className="p-3 text-center font-semibold text-pres-text-secondary">Obligaciones</th>
                <th className="p-3 text-right font-semibold text-pres-text-secondary">Saldo</th>
              </tr>
            </thead>
            <tbody>
              {reporte.rps.length === 0 ? (
                <tr>
                  <td colSpan={11} className="p-8 text-center text-pres-text-muted transition-colors">
                    No hay RPs para este rubro con los filtros seleccionados
                  </td>
                </tr>
              ) : (
                reporte.rps.map((rp) => (
                  <tr 
                    key={rp.id} 
                    className="border-b border-pres-border hover:bg-pres-bg-inset transition-colors"
                  >
                    <td className="p-3">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-medium text-green-700 dark:text-green-400">
                          {rp.numero_rp}
                        </span>
                        {rp.es_multirrubro && (
                          <Badge variant="outline" className="text-xs border-pres-border">
                            Multi ({rp.cantidad_rubros})
                          </Badge>
                        )}
                      </div>
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      {formatDate(rp.fecha_expedicion || rp.fecha_creacion)}
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      <div>
                        <div className="font-mono text-xs">{rp.cdp_numero || 'N/A'}</div>
                        {rp.cdp_fecha && (
                          <div className="text-xs text-pres-text-muted">{formatDate(rp.cdp_fecha)}</div>
                        )}
                      </div>
                    </td>
                    <td className="p-3 text-pres-text-secondary max-w-xs truncate transition-colors" title={rp.objeto_contractual}>
                      {rp.objeto_contractual}
                    </td>
                    <td className="p-3 text-center">
                      {getTipoContratoBadge(rp.tipo_contrato)}
                    </td>
                    <td className="p-3 text-right font-mono text-pres-text transition-colors">
                      {formatCurrency(rp.valor_total_rp)}
                    </td>
                    <td className="p-3 text-right font-mono font-semibold text-green-700 dark:text-green-400">
                      {formatCurrency(rp.valor_rubro)}
                    </td>
                    <td className="p-3 text-center">
                      {getEstadoBadge(rp.estado)}
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      {rp.beneficiario_nombre ? (
                        <div>
                          <div className="font-medium">{rp.beneficiario_nombre}</div>
                          <div className="text-xs text-pres-text-muted">{rp.beneficiario_documento}</div>
                        </div>
                      ) : (
                        <span className="text-pres-text-muted">Sin beneficiario</span>
                      )}
                    </td>
                    <td className="p-3 text-center">
                      {rp.numero_obligaciones && rp.numero_obligaciones > 0 ? (
                        <div>
                          <Badge variant="outline" className="text-xs border-pres-border">
                            {rp.numero_obligaciones}
                          </Badge>
                          {rp.valor_obligado && (
                            <div className="text-xs text-pres-text-secondary mt-1 transition-colors">
                              {formatCurrency(rp.valor_obligado)}
                            </div>
                          )}
                        </div>
                      ) : (
                        <span className="text-pres-text-muted">-</span>
                      )}
                    </td>
                    <td className="p-3 text-right">
                      {rp.saldo_por_obligar && rp.saldo_por_obligar > 0 ? (
                        <span className="font-mono text-sm text-green-700 dark:text-green-400">
                          {formatCurrency(rp.saldo_por_obligar)}
                        </span>
                      ) : (
                        <span className="text-pres-text-muted">-</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
            {reporte.rps.length > 0 && (
              <tfoot>
                <tr className="bg-pres-bg-inset font-semibold transition-colors">
                  <td colSpan={5} className="p-3 text-right text-pres-text-secondary">
                    TOTALES:
                  </td>
                  <td className="p-3 text-right font-mono text-pres-text">
                    {formatCurrency(
                      reporte.rps.reduce((sum, rp) => sum + rp.valor_total_rp, 0)
                    )}
                  </td>
                  <td className="p-3 text-right font-mono font-bold text-green-700 dark:text-green-400">
                    {formatCurrency(reporte.estadisticas.valor_total)}
                  </td>
                  <td colSpan={2}></td>
                  <td className="p-3 text-right font-mono text-pres-text transition-colors">
                    {formatCurrency(reporte.estadisticas.valor_obligado_total || 0)}
                  </td>
                  <td className="p-3 text-right font-mono text-green-700 dark:text-green-400">
                    {formatCurrency(reporte.estadisticas.saldo_por_obligar_total || 0)}
                  </td>
                </tr>
              </tfoot>
            )}
          </table>
        </div>

        {/* Información adicional sobre obligaciones */}
        {reporte.estadisticas.cantidad_contratos > 0 && (
          <Card className="bg-green-50 dark:bg-green-950/40 border-green-200 dark:border-green-800">
            <CardContent className="p-4">
              <div className="grid grid-cols-3 gap-4 text-sm">
                <div>
                  <p className="text-green-700 dark:text-green-400 font-semibold">Contratos Registrados</p>
                  <p className="text-2xl font-bold text-green-900 dark:text-green-200">{reporte.estadisticas.cantidad_contratos}</p>
                </div>
                <div>
                  <p className="text-green-700 dark:text-green-400 font-semibold">Valor Obligado Total</p>
                  <p className="text-xl font-bold text-green-900 dark:text-green-200">
                    {formatCurrency(reporte.estadisticas.valor_obligado_total || 0)}
                  </p>
                </div>
                <div>
                  <p className="text-green-700 dark:text-green-400 font-semibold">Saldo por Obligar</p>
                  <p className="text-xl font-bold text-green-900 dark:text-green-200">
                    {formatCurrency(reporte.estadisticas.saldo_por_obligar_total || 0)}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </CardContent>
    </Card>
  )
}