/**
 * Vista principal del módulo de Ingresos Presupuestales
 * REFACTORIZADO: Siguiendo GUIA_COLORES_MODULARES.md y GUIA_ESTANDAR_FORMULARIOS.md
 * 
 * Puede ser renderizada de dos formas:
 * 1. Como ruta de React Router (/presupuestal/ingresos)
 * 2. Como vista embebida en Dashboard (currentView === 'presupuestal-ingresos')
 */

import React, { useState, useCallback, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { VisuallyHidden } from '@radix-ui/react-visually-hidden'
import { Plus, DollarSign, FileText, BarChart3, RefreshCw, FileSpreadsheet, X, TrendingUp, Undo2 } from 'lucide-react'
import { TutorialButton } from '@/components/ui/TutorialButton'
import { ingresosTutorial } from '@/hooks/tutorials/tutorialConfigs'
import { EstadisticasCard } from '../components/common/EstadisticasCard'
import { TablaReconocimientos, ModificarReconocimientoDialog, DetalleReconocimientoDialog } from '../components/reconocimientos'
import { TablaRecaudos, DetalleRecaudoDialog, ReporteConsignaciones } from '../components/recaudos'
import { TablaProyecciones } from '../components/proyecciones/TablaProyecciones'
import { TablaCartera, GraficoAging } from '../components/cartera'
import { ReintegrosPage } from './ReintegrosPage'
import { ReconocerIngresoForm } from '../forms/reconocimientos/ReconocerIngresoForm'
import { AnularReconocimientoForm } from '../forms/reconocimientos/AnularReconocimientoForm'
import { RegistrarRecaudoForm } from '../forms/recaudos/RegistrarRecaudoForm'
import { AnularRecaudoForm } from '../forms/recaudos/AnularRecaudoForm'
import { ConciliarRecaudoForm } from '../forms/recaudos/ConciliarRecaudoForm'
import { SincronizarRubrosModal } from '../components/proyecciones/SincronizarRubrosModal'
import { useToast } from '@/hooks/use-toast'
import {
  useProyeccionesIngresos,
  useReconocimientosIngresos,
  useRecaudosIngresos,
  useCarteraIngresos,
} from '../hooks'
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia'
import type { IngresoReconocidoList, IngresoRecaudadoList } from '../types'

/** Formatea un valor numérico como moneda COP */
const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value)
}

export const IngresosMainView: React.FC = () => {
  const { toast } = useToast()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('resumen')

  // Handler para cerrar - navegar de vuelta al dashboard
  const handleCerrar = useCallback(() => {
    navigate('/dashboard/presupuestal')
  }, [navigate])

  // Estados para formularios principales
  const [showReconocerForm, setShowReconocerForm] = useState(false)
  const [showRecaudoForm, setShowRecaudoForm] = useState(false)
  const [showSincronizarModal, setShowSincronizarModal] = useState(false)
  const [showModificarDialog, setShowModificarDialog] = useState(false)

  // Estados para anular/conciliar
  const [showAnularReconocimiento, setShowAnularReconocimiento] = useState(false)
  const [showAnularRecaudo, setShowAnularRecaudo] = useState(false)
  const [showConciliarRecaudo, setShowConciliarRecaudo] = useState(false)

  // Estados para diálogos de detalle
  const [showDetalleReconocimiento, setShowDetalleReconocimiento] = useState(false)
  const [showDetalleRecaudo, setShowDetalleRecaudo] = useState(false)

  // Estado para reporte de consignaciones
  const [showReporteConsignaciones, setShowReporteConsignaciones] = useState(false)

  // Estados para elementos seleccionados
  const [reconocimientoSeleccionado, setReconocimientoSeleccionado] = useState<number | undefined>(undefined)
  const [reconocimientoParaModificar, setReconocimientoParaModificar] = useState<IngresoReconocidoList | null>(null)
  const [reconocimientoParaAnular, setReconocimientoParaAnular] = useState<IngresoReconocidoList | null>(null)
  const [reconocimientoParaDetalle, setReconocimientoParaDetalle] = useState<IngresoReconocidoList | null>(null)
  const [recaudoParaAnular, setRecaudoParaAnular] = useState<IngresoRecaudadoList | null>(null)
  const [recaudoParaConciliar, setRecaudoParaConciliar] = useState<IngresoRecaudadoList | null>(null)
  const [recaudoParaDetalle, setRecaudoParaDetalle] = useState<IngresoRecaudadoList | null>(null)

  // Obtener vigencia fiscal del usuario
  const { vigenciaActual } = useVigencia()
  const vigenciaFiscal = vigenciaActual?.anio

  // Hooks de queries
  const { data: proyecciones, isLoading: loadingProyecciones } =
    useProyeccionesIngresos({ vigencia_fiscal: vigenciaFiscal || 0 })
  const { data: reconocimientos, isLoading: loadingReconocimientos } =
    useReconocimientosIngresos()
  const { data: recaudos, isLoading: loadingRecaudos } = useRecaudosIngresos()
  const { data: cartera, isLoading: loadingCartera } = useCarteraIngresos()

  // Calcular totales con useMemo
  const totalProyectado = useMemo(() => proyecciones?.reduce(
    (sum, p) => sum + parseFloat(p.valor_proyectado_actual),
    0
  ) || 0, [proyecciones])

  const totalReconocido = useMemo(() => proyecciones?.reduce(
    (sum, p) => sum + parseFloat(p.valor_reconocido),
    0
  ) || 0, [proyecciones])

  const totalRecaudado = useMemo(() => proyecciones?.reduce(
    (sum, p) => sum + parseFloat(p.valor_recaudado),
    0
  ) || 0, [proyecciones])

  // Handler para modificar reconocimiento
  const handleModificar = useCallback((reconocimiento: IngresoReconocidoList) => {
    setReconocimientoParaModificar(reconocimiento)
    setShowModificarDialog(true)
  }, [])

  // Handler para anular reconocimiento
  const handleAnularReconocimiento = useCallback((reconocimiento: IngresoReconocidoList) => {
    setReconocimientoParaAnular(reconocimiento)
    setShowAnularReconocimiento(true)
  }, [])

  // Handler para recaudar desde reconocimiento
  const handleRecaudar = useCallback((reconocimiento: IngresoReconocidoList) => {
    setReconocimientoSeleccionado(reconocimiento.id)
    setShowRecaudoForm(true)
  }, [])

  // Handler para anular recaudo
  const handleAnularRecaudo = useCallback((recaudo: IngresoRecaudadoList) => {
    setRecaudoParaAnular(recaudo)
    setShowAnularRecaudo(true)
  }, [])

  // Handler para conciliar recaudo
  const handleConciliarRecaudo = useCallback((recaudo: IngresoRecaudadoList) => {
    setRecaudoParaConciliar(recaudo)
    setShowConciliarRecaudo(true)
  }, [])

  // Handler para ver detalle de reconocimiento
  const handleVerDetalleReconocimiento = useCallback((reconocimiento: IngresoReconocidoList) => {
    setReconocimientoParaDetalle(reconocimiento)
    setShowDetalleReconocimiento(true)
  }, [])

  // Handler para ver detalle de recaudo
  const handleVerDetalleRecaudo = useCallback((recaudo: IngresoRecaudadoList) => {
    setRecaudoParaDetalle(recaudo)
    setShowDetalleRecaudo(true)
  }, [])

  const renderResumen = () => (
    <div className="space-y-6">
      {/* Estadísticas principales */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4" data-tutorial="estadisticas">
        <EstadisticasCard
          titulo="Presupuesto Proyectado"
          valor={formatCurrency(totalProyectado)}
          subtitulo={`${proyecciones?.length || 0} rubros`}
          icono={<FileText className="h-4 w-4" />}
          colorScheme="blue"
        />

        <EstadisticasCard
          titulo="Total Reconocido"
          valor={formatCurrency(totalReconocido)}
          subtitulo={`${reconocimientos?.length || 0} documentos`}
          icono={<FileText className="h-4 w-4" />}
          badge={{
            texto: totalProyectado > 0
              ? `${((totalReconocido / totalProyectado) * 100).toFixed(1)}%`
              : '0.0%',
            variant: 'secondary',
          }}
          colorScheme="green"
        />

        <EstadisticasCard
          titulo="Total Recaudado"
          valor={formatCurrency(totalRecaudado)}
          subtitulo={`${recaudos?.length || 0} recaudos`}
          icono={<DollarSign className="h-4 w-4" />}
          badge={{
            texto: totalReconocido > 0
              ? `${((totalRecaudado / totalReconocido) * 100).toFixed(1)}%`
              : '0.0%',
            variant: 'default',
          }}
          colorScheme="purple"
        />

        <EstadisticasCard
          titulo="Cartera Pendiente"
          valor={formatCurrency(totalReconocido - totalRecaudado)}
          subtitulo={`${cartera?.indicadores.cantidad_vencidos || 0} vencidos`}
          icono={<BarChart3 className="h-4 w-4" />}
          badge={{
            texto: cartera?.indicadores.cantidad_vencidos
              ? 'Con vencidos'
              : 'Al día',
            variant: cartera?.indicadores.cantidad_vencidos
              ? 'destructive'
              : 'default',
          }}
          colorScheme="orange"
        />
      </div>

      {/* Acciones rápidas */}
      <Card>
        <CardHeader>
          <CardTitle>Acciones Rápidas</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => setShowReconocerForm(true)} data-tutorial="btn-reconocer">
              <Plus className="h-4 w-4 mr-2" />
              Reconocer Ingreso
            </Button>
            <Button variant="outline" onClick={() => setShowRecaudoForm(true)} data-tutorial="btn-recaudar">
              <DollarSign className="h-4 w-4 mr-2" />
              Registrar Recaudo
            </Button>
            <Button variant="outline" onClick={() => setActiveTab('cartera')} data-tutorial="btn-ver-cartera">
              <BarChart3 className="h-4 w-4 mr-2" />
              Ver Cartera
            </Button>
            <Button
              variant="secondary"
              onClick={() => setShowSincronizarModal(true)}
              className="ml-auto"
              data-tutorial="btn-sincronizar"
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Sincronizar Rubros Aprobados
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Tabla de reconocimientos recientes */}
      <Card>
        <CardHeader>
          <CardTitle>Reconocimientos Recientes</CardTitle>
        </CardHeader>
        <CardContent data-tutorial="tabla-reconocimientos">
          <TablaReconocimientos
            datos={reconocimientos?.slice(0, 10) || []}
            loading={loadingReconocimientos}
            onVerDetalle={handleVerDetalleReconocimiento}
            onRecaudar={handleRecaudar}
            onAnular={handleAnularReconocimiento}
            onModificar={handleModificar}
          />
        </CardContent>
      </Card>
    </div>
  )

  // Renderizar formularios si están activos
  if (showReconocerForm) {
    return (
      <ReconocerIngresoForm
        onClose={() => setShowReconocerForm(false)}
        onSuccess={() => {
          setShowReconocerForm(false)
          toast({
            title: "Reconocimiento creado",
            description: "El reconocimiento de ingreso se ha registrado exitosamente.",
          })
        }}
      />
    )
  }

  if (showRecaudoForm) {
    return (
      <RegistrarRecaudoForm
        reconocimiento_id={reconocimientoSeleccionado}
        onClose={() => {
          setShowRecaudoForm(false)
          setReconocimientoSeleccionado(undefined)
        }}
        onSuccess={() => {
          setShowRecaudoForm(false)
          setReconocimientoSeleccionado(undefined)
          toast({
            title: "Recaudo registrado",
            description: "El recaudo de ingreso se ha registrado exitosamente.",
          })
        }}
      />
    )
  }

  return (
    <div className="space-y-2.5 px-4">
      {/* ========== HEADER PRINCIPAL ========== */}
      <div className="space-y-1.5">
        {/* Top Row - Code + Actions */}
        <div className="flex items-center justify-between">
          <span className="pres-code text-green-600 dark:text-green-400 transition-colors">
            [SYSTEM:INGRESOS]
          </span>

          <div className="flex items-center gap-2">
            {/* Botón de ayuda */}
            <TutorialButton tutorial={ingresosTutorial} />

            {/* Botón cerrar */}
            <Button
              variant="ghost"
              size="sm"
              onClick={handleCerrar}
              className="h-8 w-8 p-0 bg-red-100 dark:bg-red-900/30 hover:bg-red-200 dark:hover:bg-red-900/50 transition-colors"
              title="Cerrar y volver"
            >
              <X className="h-4 w-4 text-red-600 dark:text-red-400" />
            </Button>
          </div>
        </div>

        {/* Title Row */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-green-600 to-emerald-700 dark:from-green-500 dark:to-emerald-600 flex items-center justify-center shadow-md transition-colors">
            <TrendingUp className="w-5 h-5 text-white" style={{ filter: 'drop-shadow(0 2px 6px rgba(0, 0, 0, 0.6))' }} />
          </div>

          <div className="flex flex-col gap-1">
            <h1 className="pres-value text-xl text-green-900 dark:text-green-200 transition-colors font-bold">
              INGRESOS PRESUPUESTALES
            </h1>
            <p className="pres-description text-sm text-emerald-700 dark:text-emerald-300 transition-colors">
              Gestión del ciclo: Proyección → Reconocimiento → Recaudo
            </p>
          </div>
        </div>
      </div>

      {/* Divider */}
      <div className="h-px w-full bg-pres-border transition-colors" />

      {/* ========== TABS DE NAVEGACIÓN ========== */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="bg-pres-bg-card border-pres-border transition-colors" data-tutorial="tabs-ingresos">
          <TabsTrigger
            value="resumen"
            className="data-[state=active]:bg-green-100 dark:data-[state=active]:bg-green-900/30 data-[state=active]:text-green-900 dark:data-[state=active]:text-green-100 transition-colors"
          >
            Resumen
          </TabsTrigger>
          <TabsTrigger
            value="proyecciones"
            data-tutorial="tab-proyecciones"
            className="data-[state=active]:bg-green-100 dark:data-[state=active]:bg-green-900/30 data-[state=active]:text-green-900 dark:data-[state=active]:text-green-100 transition-colors"
          >
            Proyecciones
          </TabsTrigger>
          <TabsTrigger
            value="reconocimientos"
            data-tutorial="tab-reconocimientos"
            className="data-[state=active]:bg-green-100 dark:data-[state=active]:bg-green-900/30 data-[state=active]:text-green-900 dark:data-[state=active]:text-green-100 transition-colors"
          >
            Reconocimientos
          </TabsTrigger>
          <TabsTrigger
            value="recaudos"
            data-tutorial="tab-recaudos"
            className="data-[state=active]:bg-green-100 dark:data-[state=active]:bg-green-900/30 data-[state=active]:text-green-900 dark:data-[state=active]:text-green-100 transition-colors"
          >
            Recaudos
          </TabsTrigger>
          <TabsTrigger
            value="cartera"
            data-tutorial="tab-cartera"
            className="data-[state=active]:bg-green-100 dark:data-[state=active]:bg-green-900/30 data-[state=active]:text-green-900 dark:data-[state=active]:text-green-100 transition-colors"
          >
            Cartera
          </TabsTrigger>
          <TabsTrigger
            value="reintegros"
            data-tutorial="tab-reintegros"
            className="data-[state=active]:bg-green-100 dark:data-[state=active]:bg-green-900/30 data-[state=active]:text-green-900 dark:data-[state=active]:text-green-100 transition-colors"
          >
            <Undo2 className="h-4 w-4 mr-1" />
            Reintegros
          </TabsTrigger>
        </TabsList>

        <TabsContent value="resumen">{renderResumen()}</TabsContent>
        <TabsContent value="proyecciones">
          <Card>
            <CardHeader>
              <CardTitle>Proyecciones de Ingresos</CardTitle>
            </CardHeader>
            <CardContent>
              <TablaProyecciones
                data={proyecciones || []}
                loading={loadingProyecciones}
                onVerDetalle={(proy) => {
                  toast({
                    title: `Proyección ${proy.rubro_codigo}`,
                    description: `Presupuesto: ${formatCurrency(parseFloat(proy.valor_proyectado_actual))}`,
                  })
                }}
                onAjustar={(_id) => {
                  toast({
                    title: "Ajuste de proyección",
                    description: "Esta funcionalidad estará disponible próximamente.",
                    variant: "default",
                  })
                }}
              />
            </CardContent>
          </Card>
        </TabsContent>
        <TabsContent value="reconocimientos">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Reconocimientos (REC-YYYY-NNNN)</CardTitle>
                <Button onClick={() => setShowReconocerForm(true)} size="sm">
                  <Plus className="h-4 w-4 mr-2" />
                  Reconocer Ingreso
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <TablaReconocimientos
                datos={reconocimientos || []}
                loading={loadingReconocimientos}
                onVerDetalle={handleVerDetalleReconocimiento}
                onRecaudar={handleRecaudar}
                onAnular={handleAnularReconocimiento}
                onModificar={handleModificar}
              />
            </CardContent>
          </Card>
        </TabsContent>
        <TabsContent value="recaudos">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Recaudos (RCA-YYYY-NNNN)</CardTitle>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setShowReporteConsignaciones(true)}
                  >
                    <FileSpreadsheet className="h-4 w-4 mr-2" />
                    Reporte
                  </Button>
                  <Button onClick={() => setShowRecaudoForm(true)} size="sm">
                    <DollarSign className="h-4 w-4 mr-2" />
                    Registrar Recaudo
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <TablaRecaudos
                data={recaudos || []}
                loading={loadingRecaudos}
                onVerDetalle={handleVerDetalleRecaudo}
                onAnular={handleAnularRecaudo}
                onConciliar={handleConciliarRecaudo}
              />
            </CardContent>
          </Card>
        </TabsContent>
        <TabsContent value="cartera">
          <div className="space-y-6">
            {/* Grid superior: Gráfico Aging + Estadísticas */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Gráfico Aging - 2 columnas */}
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Distribución de Cartera por Aging</CardTitle>
                </CardHeader>
                <CardContent>
                  {loadingCartera ? (
                    <div className="flex items-center justify-center h-64">
                      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-pres-border"></div>
                    </div>
                  ) : cartera?.aging ? (
                    <GraficoAging aging={cartera.aging} />
                  ) : (
                    <p className="text-pres-text-muted text-center py-12">
                      No hay datos de aging disponibles
                    </p>
                  )}
                </CardContent>
              </Card>

              {/* Estadísticas de Cartera - 1 columna */}
              <Card>
                <CardHeader>
                  <CardTitle>Indicadores de Cartera</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div>
                      <p className="text-sm text-pres-text-secondary">Reconocido Total</p>
                      <p className="text-2xl font-bold text-pres-text">
                        {formatCurrency(parseFloat(cartera?.indicadores.total_reconocido || '0'))}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-pres-text-secondary">Recaudado Total</p>
                      <p className="text-xl font-semibold text-green-600">
                        {formatCurrency(parseFloat(cartera?.indicadores.total_recaudado || '0'))}
                      </p>
                      <p className="text-xs text-pres-text-muted">
                        {cartera?.indicadores.porcentaje_recaudado || '0'}% ejecutado
                      </p>
                    </div>
                    <div className="border-t pt-4">
                      <p className="text-sm text-pres-text-secondary">Saldo Vencido</p>
                      <p className="text-xl font-semibold text-red-600">
                        {cartera?.indicadores.cantidad_vencidos || 0} documentos
                      </p>
                      <p className="text-lg font-semibold text-red-600">
                        {formatCurrency(parseFloat(cartera?.indicadores.valor_vencido || '0'))}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-pres-text-secondary">Saldo Vigente</p>
                      <p className="text-xl font-semibold text-blue-600">
                        {formatCurrency(parseFloat(cartera?.indicadores.valor_vigente || '0'))}
                      </p>
                    </div>
                    <div className="border-t pt-4">
                      <p className="text-sm text-pres-text-secondary">Cantidad Total</p>
                      <p className="text-xl font-semibold text-pres-text">
                        {cartera?.indicadores.cantidad_total || 0} documentos
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Tabla de Cartera - ancho completo */}
            <Card>
              <CardHeader>
                <CardTitle>Detalle de Cartera por Documento</CardTitle>
              </CardHeader>
              <CardContent>
                <TablaCartera
                  data={cartera?.reconocimientos || []}
                  loading={loadingCartera}
                  onVerDetalle={(rec) => {
                    // Buscar el reconocimiento completo en la lista
                    const reconocimiento = reconocimientos?.find(r => r.id === rec.id)
                    if (reconocimiento) {
                      handleVerDetalleReconocimiento(reconocimiento)
                    }
                  }}
                  onRegistrarRecaudo={(reconocimientoId) => {
                    setReconocimientoSeleccionado(reconocimientoId)
                    setShowRecaudoForm(true)
                  }}
                />
              </CardContent>
            </Card>
          </div>
        </TabsContent>
        <TabsContent value="reintegros">
          <ReintegrosPage />
        </TabsContent>
      </Tabs>

      {/* Modal de Sincronización */}
      <SincronizarRubrosModal
        open={showSincronizarModal}
        onOpenChange={setShowSincronizarModal}
        vigencia={vigenciaFiscal || 0}
        onSuccess={() => {
          toast({
            title: "Sincronización completada",
            description: "Los rubros de ingresos han sido sincronizados.",
          })
        }}
        onVerProyecciones={() => {
          setActiveTab('proyecciones')
        }}
      />

      {/* Diálogo de Modificar Reconocimiento */}
      <ModificarReconocimientoDialog
        open={showModificarDialog}
        onOpenChange={(open) => {
          setShowModificarDialog(open)
          if (!open) setReconocimientoParaModificar(null)
        }}
        reconocimiento={reconocimientoParaModificar}
        onSuccess={() => {
          toast({
            title: "Modificación registrada",
            description: "El reconocimiento ha sido modificado exitosamente.",
          })
        }}
      />

      {/* Diálogo de Anular Reconocimiento */}
      <Dialog open={showAnularReconocimiento} onOpenChange={setShowAnularReconocimiento}>
        <DialogContent className="max-w-lg">
          <VisuallyHidden>
            <DialogHeader>
              <DialogTitle>Anular Reconocimiento</DialogTitle>
              <DialogDescription>Formulario para anular un reconocimiento de ingreso</DialogDescription>
            </DialogHeader>
          </VisuallyHidden>
          {reconocimientoParaAnular && (
            <AnularReconocimientoForm
              reconocimientoId={reconocimientoParaAnular.id}
              numeroReconocimiento={reconocimientoParaAnular.numero_reconocimiento}
              onClose={() => {
                setShowAnularReconocimiento(false)
                setReconocimientoParaAnular(null)
              }}
              onSuccess={() => {
                toast({
                  title: "Reconocimiento anulado",
                  description: "El reconocimiento ha sido anulado exitosamente.",
                  variant: "destructive",
                })
              }}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Diálogo de Anular Recaudo */}
      <Dialog open={showAnularRecaudo} onOpenChange={setShowAnularRecaudo}>
        <DialogContent className="max-w-lg">
          <VisuallyHidden>
            <DialogHeader>
              <DialogTitle>Anular Recaudo</DialogTitle>
              <DialogDescription>Formulario para anular un recaudo de ingreso</DialogDescription>
            </DialogHeader>
          </VisuallyHidden>
          {recaudoParaAnular && (
            <AnularRecaudoForm
              recaudoId={recaudoParaAnular.id}
              numeroRecaudo={recaudoParaAnular.numero_recaudo}
              onClose={() => {
                setShowAnularRecaudo(false)
                setRecaudoParaAnular(null)
              }}
              onSuccess={() => {
                toast({
                  title: "Recaudo anulado",
                  description: "El recaudo ha sido anulado exitosamente.",
                  variant: "destructive",
                })
              }}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Diálogo de Conciliar Recaudo */}
      <Dialog open={showConciliarRecaudo} onOpenChange={setShowConciliarRecaudo}>
        <DialogContent className="max-w-lg">
          <VisuallyHidden>
            <DialogHeader>
              <DialogTitle>Conciliar Recaudo</DialogTitle>
              <DialogDescription>Formulario para conciliar un recaudo con contabilidad</DialogDescription>
            </DialogHeader>
          </VisuallyHidden>
          {recaudoParaConciliar && (
            <ConciliarRecaudoForm
              recaudoId={recaudoParaConciliar.id}
              numeroRecaudo={recaudoParaConciliar.numero_recaudo}
              onClose={() => {
                setShowConciliarRecaudo(false)
                setRecaudoParaConciliar(null)
              }}
              onSuccess={() => {
                toast({
                  title: "Recaudo conciliado",
                  description: "El recaudo ha sido conciliado con contabilidad.",
                })
              }}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Diálogo de Detalle de Reconocimiento */}
      <DetalleReconocimientoDialog
        open={showDetalleReconocimiento}
        onOpenChange={(open) => {
          setShowDetalleReconocimiento(open)
          if (!open) setReconocimientoParaDetalle(null)
        }}
        reconocimiento={reconocimientoParaDetalle}
      />

      {/* Diálogo de Detalle de Recaudo */}
      <DetalleRecaudoDialog
        open={showDetalleRecaudo}
        onOpenChange={(open) => {
          setShowDetalleRecaudo(open)
          if (!open) setRecaudoParaDetalle(null)
        }}
        recaudo={recaudoParaDetalle}
      />

      {/* Reporte de Consignaciones */}
      <ReporteConsignaciones
        open={showReporteConsignaciones}
        onOpenChange={setShowReporteConsignaciones}
        recaudos={recaudos || []}
      />
    </div>
  )
}
