/**
 * Componente: Reporte de CDPs por Rubro
 * 
 * Muestra todos los CDPs que afectan un rubro presupuestal específico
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
import { Loader2, Printer, Download, FileSpreadsheet, Search, Calendar } from 'lucide-react'
import { useToast } from '@/hooks/use-toast'
import { cn } from '@/lib/utils'
import reportesService from '../services/reportesService'
import type { ReporteCDPsPorRubro, CDPRubro } from '../types/reportes.types'
import { logger } from '@/utils/logger'

interface Props {
  rubroId: number
  vigencia: number
  onClose?: () => void
}

export default function ReporteCDPsPorRubro({ rubroId, vigencia, onClose }: Props) {
  const [reporte, setReporte] = useState<ReporteCDPsPorRubro | null>(null)
  const [cargando, setCargando] = useState(false)
  const [exportando, setExportando] = useState(false)
  const [filtroEstado, setFiltroEstado] = useState<string>('todos')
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
      const data = await reportesService.obtenerReporteCDPsPorRubro(
        rubroId,
        vigencia,
        estado,
        fechaDesde || undefined,
        fechaHasta || undefined
      )
      setReporte(data)
    } catch (error) {
      logger.error('Error cargando reporte:', error)
      toast({
        title: 'Error',
        description: 'No se pudo cargar el reporte de CDPs',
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
    setFechaDesde('')
    setFechaHasta('')
  }

  const exportarExcel = async () => {
    if (!reporte) return
    setExportando(true)
    try {
      const estado = filtroEstado === 'todos' ? undefined : filtroEstado
      await reportesService.exportarCDPsPorRubroExcel(
        rubroId,
        vigencia,
        estado,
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
      ELABORADO: { label: 'Elaborado', className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/50 dark:text-yellow-300' },
      CERTIFICADO: { label: 'Certificado', className: 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300' },
      ANULADO: { label: 'Anulado', className: 'bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300' }
    }
    const conf = config[estado as keyof typeof config] || config.ELABORADO
    return (
      <Badge className={cn('font-medium', conf.className)}>
        {conf.label}
      </Badge>
    )
  }

  if (cargando) {
    return (
      <div className="flex items-center justify-center p-12">
        <Loader2 className="h-8 w-8 animate-spin text-pres-text-muted" />
      </div>
    )
  }

  if (!reporte) return null

  return (
    <Card className="w-full border-pres-border bg-pres-bg-card transition-colors">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-2xl font-bold text-pres-text transition-colors">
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
            <p className="text-xs text-pres-text-secondary transition-colors">Ejecutado (CDPs)</p>
            <p className="text-sm font-semibold text-blue-700 dark:text-blue-400">
              {formatCurrency(reporte.rubro.ejecutado)}
            </p>
          </div>
          <div>
            <p className="text-xs text-pres-text-secondary transition-colors">Disponible</p>
            <p className={cn(
              "text-sm font-semibold",
              reporte.rubro.disponible >= 0 ? 'text-green-700 dark:text-green-400' : 'text-red-700 dark:text-red-400'
            )}>
              {formatCurrency(reporte.rubro.disponible)}
            </p>
          </div>
        </div>

        {/* Estadísticas de CDPs */}
        <div className="grid grid-cols-6 gap-4">
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-pres-text-secondary mb-1 transition-colors">Total CDPs</p>
              <p className="text-2xl font-bold text-pres-text transition-colors">
                {reporte.estadisticas.cantidad_cdps}
              </p>
            </CardContent>
          </Card>
          <Card className="bg-blue-50 dark:bg-blue-950/50 border-blue-200 dark:border-blue-800">
            <CardContent className="p-4">
              <p className="text-xs text-blue-600 dark:text-blue-400 mb-1 font-semibold">Valor Histórico</p>
              <p className="text-lg font-semibold text-blue-800 dark:text-blue-300">
                {formatCurrency(reporte.estadisticas.valor_historico)}
              </p>
              <p className="text-[10px] text-blue-600 dark:text-blue-400 mt-1">Original CDPs</p>
            </CardContent>
          </Card>
          <Card className="bg-green-50 dark:bg-green-950/50 border-green-200 dark:border-green-800">
            <CardContent className="p-4">
              <p className="text-xs text-green-600 dark:text-green-400 mb-1 font-semibold">Valor Real</p>
              <p className="text-lg font-semibold text-green-800 dark:text-green-300">
                {formatCurrency(reporte.estadisticas.valor_real)}
              </p>
              <p className="text-[10px] text-green-600 dark:text-green-400 mt-1">Después de liberaciones</p>
            </CardContent>
          </Card>
          <Card className="bg-orange-50 dark:bg-orange-950/50 border-orange-200 dark:border-orange-800">
            <CardContent className="p-4">
              <p className="text-xs text-orange-600 dark:text-orange-400 mb-1 font-semibold">Liberaciones</p>
              <p className="text-lg font-semibold text-orange-800 dark:text-orange-300">
                {formatCurrency(reporte.estadisticas.liberaciones)}
              </p>
              <p className="text-[10px] text-orange-600 dark:text-orange-400 mt-1">Saldos liberados</p>
            </CardContent>
          </Card>
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-4">
              <p className="text-xs text-green-600 dark:text-green-400 mb-1">Certificados</p>
              <p className="text-lg font-semibold text-green-700 dark:text-green-400">
                {formatCurrency(reporte.estadisticas.valor_certificados)}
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

        {/* Explicación de Valores */}
        {reporte.estadisticas.liberaciones > 0 && (
          <div className="flex items-start gap-3 p-4 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg">
            <div className="flex-shrink-0 w-8 h-8 bg-amber-100 dark:bg-amber-900/50 rounded-full flex items-center justify-center">
              <span className="text-amber-600 dark:text-amber-400 font-bold text-sm">ℹ</span>
            </div>
            <div className="flex-1 text-sm text-amber-900 dark:text-amber-200">
              <p className="font-semibold mb-1">Interpretación de Valores:</p>
              <ul className="space-y-1 text-xs">
                <li>
                  <span className="font-semibold text-blue-700 dark:text-blue-400">Valor Histórico:</span> Monto original con el cual se crearon los CDPs (inmutable para auditoría)
                </li>
                <li>
                  <span className="font-semibold text-green-700 dark:text-green-400">Valor Real:</span> Monto efectivamente ejecutado en RPs, incorporando las liberaciones de saldos
                </li>
                <li>
                  <span className="font-semibold text-orange-700 dark:text-orange-400">Liberaciones:</span> Diferencia entre CDPs certificados y RPs expedidos (saldos liberados por diferencias contractuales)
                </li>
              </ul>
            </div>
          </div>
        )}

        {/* Filtros */}
        <Card className="print:hidden border-pres-border bg-pres-bg-card transition-colors">
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-semibold text-pres-text transition-colors">Filtros</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-4 gap-4">
              <div>
                <Label htmlFor="estado">Estado</Label>
                <Select value={filtroEstado} onValueChange={setFiltroEstado}>
                  <SelectTrigger id="estado">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="todos">Todos</SelectItem>
                    <SelectItem value="ELABORADO">Elaborado</SelectItem>
                    <SelectItem value="CERTIFICADO">Certificado</SelectItem>
                    <SelectItem value="ANULADO">Anulado</SelectItem>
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
                <Button onClick={aplicarFiltros} className="flex-1">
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

        {/* Tabla de CDPs */}
        <div className="overflow-x-auto border border-pres-border rounded-lg transition-colors">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-pres-bg-inset border-b border-pres-border transition-colors">
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Número CDP</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">F. Elaboración</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">F. Expedición</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Objeto</th>
                <th className="p-3 text-right font-semibold text-pres-text-secondary">Valor CDP</th>
                <th className="p-3 text-right font-semibold text-pres-text-secondary">Valor Rubro</th>
                <th className="p-3 text-center font-semibold text-pres-text-secondary">Estado</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Beneficiario</th>
                <th className="p-3 text-left font-semibold text-pres-text-secondary">Elaborado Por</th>
              </tr>
            </thead>
            <tbody>
              {reporte.cdps.length === 0 ? (
                <tr>
                  <td colSpan={9} className="p-8 text-center text-pres-text-muted transition-colors">
                    No hay CDPs para este rubro con los filtros seleccionados
                  </td>
                </tr>
              ) : (
                reporte.cdps.map((cdp) => (
                  <tr 
                    key={cdp.id} 
                    className="border-b border-pres-border hover:bg-pres-bg-inset transition-colors"
                  >
                    <td className="p-3">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-medium text-blue-700 dark:text-blue-400">
                          {cdp.numero_cdp}
                        </span>
                        {cdp.es_multirrubro && (
                          <Badge variant="outline" className="text-xs border-pres-border">
                            Multi ({cdp.cantidad_rubros})
                          </Badge>
                        )}
                      </div>
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      {formatDate(cdp.fecha_elaboracion)}
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      {formatDate(cdp.fecha_expedicion)}
                    </td>
                    <td className="p-3 text-pres-text-secondary max-w-xs truncate transition-colors" title={cdp.objeto}>
                      {cdp.objeto}
                    </td>
                    <td className="p-3 text-right font-mono text-pres-text transition-colors">
                      {formatCurrency(cdp.valor_cdp)}
                    </td>
                    <td className="p-3 text-right font-mono font-semibold text-blue-700 dark:text-blue-400">
                      {formatCurrency(cdp.valor_rubro)}
                    </td>
                    <td className="p-3 text-center">
                      {getEstadoBadge(cdp.estado)}
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      {cdp.beneficiario ? (
                        <div>
                          <div className="font-medium">{cdp.beneficiario}</div>
                          <div className="text-xs text-pres-text-muted">{cdp.beneficiario_nit}</div>
                        </div>
                      ) : (
                        <span className="text-pres-text-muted">Sin beneficiario</span>
                      )}
                    </td>
                    <td className="p-3 text-pres-text-secondary transition-colors">
                      {cdp.elaborado_por || 'N/A'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
            {reporte.cdps.length > 0 && (
              <tfoot>
                <tr className="bg-pres-bg-inset font-semibold transition-colors">
                  <td colSpan={4} className="p-3 text-right text-pres-text-secondary">
                    TOTALES:
                  </td>
                  <td className="p-3 text-right font-mono text-pres-text">
                    {formatCurrency(
                      reporte.cdps.reduce((sum, cdp) => sum + cdp.valor_cdp, 0)
                    )}
                  </td>
                  <td className="p-3 text-right font-mono font-bold text-blue-700 dark:text-blue-400">
                    {formatCurrency(reporte.estadisticas.valor_total)}
                  </td>
                  <td colSpan={3}></td>
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      </CardContent>
    </Card>
  )
}
