/**
 * Dashboard Presupuestal Mejorado
 * Compone todos los widgets del dashboard en un grid responsivo
 */
import { Loader2, AlertTriangle, RefreshCw } from 'lucide-react'
import {
  useResumenPresupuestal,
  useEjecucionPorTipo,
  useTopRubros,
  useAlertasPresupuestales,
  useEjecucionMensual,
} from '../hooks/useDashboardEnhanced'
import {
  ResumenPresupuestalCards,
  GraficoEjecucionMensual,
  GraficoEjecucionPorTipo,
  TablaTopRubros,
  AlertasPresupuestales,
  ResumenIngresosCard,
  ResumenReservasCard,
} from '../components/dashboard-enhanced'

export function PresupuestalDashboardEnhancedPage() {
  const resumen = useResumenPresupuestal()
  const tipoGasto = useEjecucionPorTipo()
  const topRubros = useTopRubros(10)
  const alertas = useAlertasPresupuestales()
  const mensual = useEjecucionMensual()

  const isLoading = resumen.isLoading
  const isError = resumen.isError

  if (isLoading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <span className="text-sm text-muted-foreground">Cargando dashboard presupuestal…</span>
        </div>
      </div>
    )
  }

  if (isError) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex flex-col items-center gap-4 rounded-lg border p-8 max-w-md">
          <AlertTriangle className="h-10 w-10 text-destructive" />
          <p className="text-center text-sm text-muted-foreground">
            No se pudieron obtener los datos del dashboard. Verifica tu conexión e intenta de nuevo.
          </p>
          <button
            onClick={() => resumen.refetch()}
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <RefreshCw className="h-4 w-4" />
            Reintentar
          </button>
        </div>
      </div>
    )
  }

  const data = resumen.data!

  return (
    <div className="space-y-6 p-6 lg:p-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Dashboard Presupuestal</h1>
        <p className="text-sm text-muted-foreground">
          Vigencia {data.vigencia} — Monitoreo del ciclo CDP → RP → OP → PP
        </p>
      </div>

      {/* Fila 1: 4 tarjetas resumen de gastos */}
      <ResumenPresupuestalCards data={data.gastos} />

      {/* Fila 2: Gráfico mensual (ancho) + Alertas (sidebar) */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1fr_380px]">
        {mensual.data ? (
          <GraficoEjecucionMensual data={mensual.data} />
        ) : (
          <div className="flex items-center justify-center rounded-lg border p-12 text-muted-foreground text-sm">
            {mensual.isLoading ? 'Cargando gráfico…' : 'Sin datos de ejecución mensual'}
          </div>
        )}

        <AlertasPresupuestales
          data={alertas.data?.alertas ?? [{ tipo: 'SIN_ALERTAS', nivel: 'info', mensaje: 'Cargando alertas…' }]}
        />
      </div>

      {/* Fila 3: Ejecución por tipo (izquierda) + Top rubros (derecha) */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <GraficoEjecucionPorTipo data={tipoGasto.data?.por_tipo ?? []} />
        <TablaTopRubros data={topRubros.data?.top_rubros ?? []} />
      </div>

      {/* Fila 4: Ingresos + Reservas */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <ResumenIngresosCard data={data.ingresos} />
        <ResumenReservasCard data={data.reservas} />
      </div>

      {/* Fila 5: Cierre de Vigencia + Integración Contable */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-lg border bg-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold tracking-wide">Cierre de Vigencia</h3>
            <span
              className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                data.cierre_vigencia.estado === 'CERRADA'
                  ? 'bg-emerald-100 text-emerald-700'
                  : data.cierre_vigencia.estado === 'ABIERTA'
                    ? 'bg-amber-100 text-amber-700'
                    : 'bg-slate-100 text-slate-700'
              }`}
            >
              {data.cierre_vigencia.estado}
            </span>
          </div>

          <p className="text-xs text-muted-foreground">
            Fecha de cierre:{' '}
            {data.cierre_vigencia.fecha_cierre
              ? new Date(data.cierre_vigencia.fecha_cierre).toLocaleDateString('es-CO')
              : 'Sin cierre ejecutado'}
          </p>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="rounded border p-2">
              <div className="text-muted-foreground">Tiene Reservas</div>
              <div className="font-semibold">{data.cierre_vigencia.tiene_reservas ? 'Sí' : 'No'}</div>
            </div>
            <div className="rounded border p-2">
              <div className="text-muted-foreground">Tiene CxP</div>
              <div className="font-semibold">{data.cierre_vigencia.tiene_cuentas_pagar ? 'Sí' : 'No'}</div>
            </div>
          </div>
        </div>

        <div className="rounded-lg border bg-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold tracking-wide">Integración Contable Automática</h3>
            <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-bold text-blue-700">
              ACTIVA
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="rounded border p-2">
              <div className="text-muted-foreground">Comprobantes</div>
              <div className="font-semibold">{data.contable.total_comprobantes}</div>
            </div>
            <div className="rounded border p-2">
              <div className="text-muted-foreground">OPs Contabilizadas</div>
              <div className="font-semibold">{data.contable.obligaciones_causadas_contabilizadas}</div>
            </div>
            <div className="rounded border p-2">
              <div className="text-muted-foreground">PPs Contabilizados</div>
              <div className="font-semibold">{data.contable.pagos_contabilizados}</div>
            </div>
            <div className="rounded border p-2">
              <div className="text-muted-foreground">Balance Débito/Crédito</div>
              <div className="font-semibold">
                {Math.abs(data.contable.total_valor_debito - data.contable.total_valor_credito) < 1
                  ? 'Cuadrado'
                  : 'Revisar'}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
