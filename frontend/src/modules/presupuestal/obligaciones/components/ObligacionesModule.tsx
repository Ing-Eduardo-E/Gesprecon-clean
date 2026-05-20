/**
 * Módulo principal de Obligaciones Presupuestales
 * Integra todas las funcionalidades de OPs
 *
 * Refactorizado:
 *  - Variables de color semánticas (pres-* / module-colors)
 *  - Soporte completo de temas claro/oscuro
 *  - Handlers estabilizados con useCallback
 *  - Secciones extraídas como componentes memoizados
 */
import { useState, useCallback, useMemo, memo } from 'react';
import { formatISODate } from '@/utils/dateUtils';
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia';
import { toast } from 'sonner';
import {
  List,
  Plus,
  Calendar,
  Download,
  Settings,
  Upload,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { cn } from '@/lib/utils';
import { getModuleColors, getMetricColors } from '@/lib/module-colors';

import ListaObligaciones from './ListaObligaciones';
import FormularioCrearDesdeCronograma from './FormularioCrearDesdeCronograma';
import FormularioCrearDesdeRP from './FormularioCrearDesdeRP';
import { DetalleOP } from './DetalleOP';
import { EditarOPForm, CausarOPForm, AnularOPForm, ImportarOPsModal } from './forms';
import {
  useEstadisticasObligaciones,
  useCuotasListas,
  useObligacion,
  type CuotaListaOP,
} from '../../hooks/useObligaciones';
import obligacionesService from '../../services/obligacionesService';

/* ── Tokens de color estables (fuera del render) ───────────────────── */
const presColors = getModuleColors('presupuestal');
const successColors = getMetricColors('success');
const warningColors = getMetricColors('warning');

/* ── Types ─────────────────────────────────────────────────────────── */
type VistaActual = 'lista' | 'crear_cronograma' | 'crear_manual' | 'detalle';
type ModalActivo = null | 'editar' | 'causar' | 'anular';

/* ── Indicadores rápidos (componente memoizado) ────────────────────── */
interface EstadisticasBarProps {
  total: number;
  elaboradas: number;
  causadas: number;
}

const EstadisticasBar = memo(function EstadisticasBar({
  total,
  elaboradas,
  causadas,
}: EstadisticasBarProps) {
  return (
    <div
      className={cn(
        'flex items-center gap-4 mr-4 px-4 py-2 rounded-lg shadow-sm',
        'bg-pres-bg-card border border-pres-border transition-colors',
      )}
    >
      <div className="text-center">
        <div className="text-sm font-semibold text-pres-text transition-colors">
          {total}
        </div>
        <div className="text-xs text-pres-text-muted transition-colors">Total OPs</div>
      </div>
      <div className="h-8 w-px bg-pres-border transition-colors" />
      <div className="text-center">
        <div className={cn('text-sm font-semibold', warningColors.icon)}>
          {elaboradas}
        </div>
        <div className="text-xs text-pres-text-muted transition-colors">Elaboradas</div>
      </div>
      <div className="h-8 w-px bg-pres-border transition-colors" />
      <div className="text-center">
        <div className={cn('text-sm font-semibold', successColors.icon)}>
          {causadas}
        </div>
        <div className="text-xs text-pres-text-muted transition-colors">Causadas</div>
      </div>
    </div>
  );
});

/* ── Tarjeta de cuota individual (componente memoizado) ─────────────── */
interface CuotaCardProps {
  cuota: CuotaListaOP;
  onSelect: (cuota: CuotaListaOP) => void;
}

const CuotaCard = memo(function CuotaCard({ cuota, onSelect }: CuotaCardProps) {
  const handleClick = useCallback(() => onSelect(cuota), [onSelect, cuota]);

  return (
    <div
      className={cn(
        'p-3 rounded-lg cursor-pointer transition-all duration-200 transform hover:scale-[1.02]',
        'bg-pres-bg-card',
        'border border-pres-border hover:border-pres-border-subtle hover:shadow-md',
      )}
      onClick={handleClick}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="text-sm font-semibold text-pres-text truncate transition-colors">
            {cuota.rp_numero} - Cuota {cuota.numero_cuota}
          </div>
          <div
            className="text-xs text-pres-text-secondary mt-1 truncate transition-colors"
            title={cuota.concepto}
          >
            {cuota.concepto}
          </div>
        </div>
        <div className="text-right flex-shrink-0">
          <div className={cn('text-sm font-bold', successColors.icon)}>
            ${parseFloat(cuota.valor_cuota).toLocaleString()}
          </div>
          <div className="text-xs text-pres-text-muted mt-1 transition-colors">
            {formatISODate(cuota.fecha_pago)}
          </div>
        </div>
      </div>
    </div>
  );
});

/* ── Sección de cuotas disponibles (componente memoizado) ──────────── */
interface CuotasSectionProps {
  cuotasData: { count: number; cuotas: CuotaListaOP[] };
  mostrarTodas: boolean;
  onToggle: () => void;
  onSeleccionar: (cuota: CuotaListaOP) => void;
}

const CuotasSection = memo(function CuotasSection({
  cuotasData,
  mostrarTodas,
  onToggle,
  onSeleccionar,
}: CuotasSectionProps) {
  const cuotasVisibles = useMemo(
    () => (mostrarTodas ? cuotasData.cuotas : cuotasData.cuotas.slice(0, 6)),
    [cuotasData.cuotas, mostrarTodas],
  );

  return (
    <Card
      className={cn(
        'shadow-sm transition-colors',
        presColors.border,
        presColors.cardBg,
      )}
    >
      <CardContent className="p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Calendar className={cn('h-5 w-5', presColors.icon)} />
            <div>
              <h3 className="font-medium text-pres-text transition-colors">
                Cuotas Listas para Generar OP
              </h3>
              <p className="text-sm text-pres-text-secondary transition-colors">
                {cuotasData.count} cuotas de cronograma disponibles para generar obligaciones
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Badge variant="secondary" className={cn('transition-colors', presColors.badge)}>
              {cuotasData.count} disponibles
            </Badge>
            <Button
              size="sm"
              className={cn(
                'gap-2 text-white',
                `bg-gradient-to-br ${presColors.gradient}`,
              )}
              onClick={() => {
                if (cuotasData.cuotas.length > 0) {
                  onSeleccionar(cuotasData.cuotas[0]);
                }
              }}
            >
              <Plus className="h-4 w-4" />
              Generar OPs
            </Button>
          </div>
        </div>

        {cuotasData.cuotas.length > 0 && (
          <div className="mt-4 space-y-3">
            <h4 className="text-sm font-semibold text-pres-text transition-colors">
              Próximas cuotas disponibles:
            </h4>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {cuotasVisibles.map((cuota) => (
                <CuotaCard key={cuota.id} cuota={cuota} onSelect={onSeleccionar} />
              ))}
            </div>

            {cuotasData.cuotas.length > 6 && (
              <div className="text-center">
                <Button
                  variant="ghost"
                  size="sm"
                  className={cn(
                    'transition-colors duration-200',
                    presColors.text,
                    'hover:bg-pres-bg-inset',
                  )}
                  onClick={onToggle}
                >
                  {mostrarTodas
                    ? 'Mostrar menos cuotas'
                    : `Ver todas las ${cuotasData.count} cuotas disponibles`}
                </Button>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
});

/* ── Componente principal ──────────────────────────────────────────── */
export default function ObligacionesModule() {
  const [vistaActual, setVistaActual] = useState<VistaActual>('lista');
  const [cuotaSeleccionada, setCuotaSeleccionada] = useState<CuotaListaOP | null>(null);
  const [mostrarTodasLasCuotas, setMostrarTodasLasCuotas] = useState(false);

  const [opSeleccionadaId, setOpSeleccionadaId] = useState<number | null>(null);
  const [modalActivo, setModalActivo] = useState<ModalActivo>(null);
  const [mostrarImportar, setMostrarImportar] = useState(false);

  const { vigenciaActual } = useVigencia();
  const vigenciaFiscal = vigenciaActual?.anio;

  const { data: estadisticas } = useEstadisticasObligaciones(vigenciaFiscal);
  const { data: cuotasData } = useCuotasListas();

  const { data: opSeleccionada, isLoading: isLoadingOP } = useObligacion(
    opSeleccionadaId || 0,
    opSeleccionadaId !== null,
  );

  /* ── Handlers estabilizados con useCallback ────────────────────── */
  const handleCrearDesdeCronograma = useCallback((cuota: CuotaListaOP) => {
    setCuotaSeleccionada(cuota);
    setVistaActual('crear_cronograma');
  }, []);

  const handleSuccessCreacion = useCallback(() => {
    setCuotaSeleccionada(null);
    setVistaActual('lista');
    setMostrarTodasLasCuotas(false);
  }, []);

  const handleCancelarCreacion = useCallback(() => {
    setCuotaSeleccionada(null);
    setVistaActual('lista');
    setMostrarTodasLasCuotas(false);
  }, []);

  const handleToggleCuotas = useCallback(() => {
    setMostrarTodasLasCuotas((prev) => !prev);
  }, []);

  const handleVerDetalle = useCallback((id: number) => {
    setOpSeleccionadaId(id);
    setVistaActual('detalle');
  }, []);

  const handleEditar = useCallback((id: number) => {
    setOpSeleccionadaId(id);
    setModalActivo('editar');
  }, []);

  const handleCausar = useCallback((id: number) => {
    setOpSeleccionadaId(id);
    setModalActivo('causar');
  }, []);

  const handleAnular = useCallback((id: number) => {
    setOpSeleccionadaId(id);
    setModalActivo('anular');
  }, []);

  const handleDescargarPDF = useCallback(async (id: number) => {
    try {
      await obligacionesService.descargarPDF(id);
      toast.success('PDF de la obligación descargado correctamente');
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No fue posible descargar el PDF de la obligación';
      toast.error('Error al descargar PDF', { description: message });
    }
  }, []);

  const handleCerrarModal = useCallback(() => {
    setModalActivo(null);
    setOpSeleccionadaId(null);
  }, []);

  const handleSuccessAccion = useCallback(() => {
    setModalActivo(null);
    setOpSeleccionadaId(null);
  }, []);

  const handleVolverALista = useCallback(() => {
    setVistaActual('lista');
    setOpSeleccionadaId(null);
  }, []);

  const handleIrALista = useCallback(() => {
    setVistaActual('lista');
    setMostrarTodasLasCuotas(false);
  }, []);

  const handleIrACrearManual = useCallback(() => {
    setVistaActual('crear_manual');
    setMostrarTodasLasCuotas(false);
  }, []);

  const handleAbrirImportar = useCallback(() => setMostrarImportar(true), []);
  const handleCerrarImportar = useCallback(() => setMostrarImportar(false), []);

  /* ── Contenido principal (selección de vista) ──────────────────── */
  const contenido = useMemo(() => {
    switch (vistaActual) {
      case 'crear_cronograma':
        return cuotaSeleccionada ? (
          <FormularioCrearDesdeCronograma
            cuota={cuotaSeleccionada}
            onSuccess={handleSuccessCreacion}
            onCancel={handleCancelarCreacion}
          />
        ) : null;

      case 'crear_manual':
        return (
          <FormularioCrearDesdeRP
            onSuccess={handleSuccessCreacion}
            onCancel={handleCancelarCreacion}
          />
        );

      case 'detalle':
        if (isLoadingOP) {
          return (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600 dark:border-blue-400" />
            </div>
          );
        }
        return opSeleccionada ? (
          <DetalleOP op={opSeleccionada} onBack={handleVolverALista} />
        ) : null;

      case 'lista':
      default:
        return (
          <ListaObligaciones
            onCrearNueva={handleIrACrearManual}
            onVerDetalle={handleVerDetalle}
            onEditar={handleEditar}
            onCausar={handleCausar}
            onAnular={handleAnular}
            onDescargarPDF={handleDescargarPDF}
          />
        );
    }
  }, [
    vistaActual,
    cuotaSeleccionada,
    isLoadingOP,
    opSeleccionada,
    handleSuccessCreacion,
    handleCancelarCreacion,
    handleVolverALista,
    handleIrACrearManual,
    handleVerDetalle,
    handleEditar,
    handleCausar,
    handleAnular,
    handleDescargarPDF,
  ]);

  return (
    <div className="space-y-6">
      {/* ── Barra de navegación ───────────────────────────────────── */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <Button
            variant={vistaActual === 'lista' ? 'default' : 'outline'}
            onClick={handleIrALista}
            className="gap-2 transition-all duration-200 hover:scale-[1.02]"
          >
            <List className="h-4 w-4" />
            Lista de OPs
          </Button>

          <Button
            variant={vistaActual === 'crear_manual' ? 'default' : 'outline'}
            onClick={handleIrACrearManual}
            className="gap-2 transition-all duration-200 hover:scale-[1.02]"
          >
            <Plus className="h-4 w-4" />
            Nueva OP
          </Button>
        </div>

        <div className="flex items-center gap-3">
          {estadisticas && (
            <EstadisticasBar
              total={estadisticas.total_ops}
              elaboradas={estadisticas.por_estado.elaboradas}
              causadas={estadisticas.por_estado.causadas}
            />
          )}

          <Button
            variant="outline"
            className="gap-2 transition-all duration-200 hover:shadow-md"
          >
            <Download className="h-4 w-4" />
            Exportar
          </Button>

          <Button
            variant="outline"
            className={cn(
              'gap-2 transition-all duration-200 hover:shadow-md',
              getMetricColors('success').badge,
            )}
            onClick={handleAbrirImportar}
          >
            <Upload className="h-4 w-4" />
            Importar
          </Button>

          <Button
            variant="outline"
            className="gap-2 transition-all duration-200 hover:shadow-md"
          >
            <Settings className="h-4 w-4" />
            Configuración
          </Button>
        </div>
      </div>

      {/* ── Cuotas disponibles (solo vista lista) ─────────────────── */}
      {vistaActual === 'lista' && cuotasData && cuotasData.count > 0 && (
        <CuotasSection
          cuotasData={cuotasData}
          mostrarTodas={mostrarTodasLasCuotas}
          onToggle={handleToggleCuotas}
          onSeleccionar={handleCrearDesdeCronograma}
        />
      )}

      {/* ── Contenido principal ───────────────────────────────────── */}
      <div className="min-h-[600px]">{contenido}</div>

      {/* ── Modales ───────────────────────────────────────────────── */}
      <Dialog open={modalActivo === 'editar'} onOpenChange={(open) => !open && handleCerrarModal()}>
        <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto bg-pres-bg-card transition-colors">
          <DialogHeader>
            <DialogTitle className="text-pres-text transition-colors">
              Editar Obligación Presupuestal
            </DialogTitle>
            <DialogDescription className="text-pres-text-secondary transition-colors">
              Modifique los datos de la OP {opSeleccionada?.numero_op}
            </DialogDescription>
          </DialogHeader>
          {opSeleccionada && (
            <EditarOPForm
              op={opSeleccionada}
              onBack={handleCerrarModal}
              onSuccess={handleSuccessAccion}
            />
          )}
        </DialogContent>
      </Dialog>

      <Dialog open={modalActivo === 'causar'} onOpenChange={(open) => !open && handleCerrarModal()}>
        <DialogContent className="max-w-lg bg-pres-bg-card transition-colors">
          <DialogHeader>
            <DialogTitle className="text-pres-text transition-colors">
              Causar Obligación Presupuestal
            </DialogTitle>
            <DialogDescription className="text-pres-text-secondary transition-colors">
              Registrar causación de la OP {opSeleccionada?.numero_op}
            </DialogDescription>
          </DialogHeader>
          {opSeleccionada && (
            <CausarOPForm
              op={opSeleccionada}
              onBack={handleCerrarModal}
              onSuccess={handleSuccessAccion}
            />
          )}
        </DialogContent>
      </Dialog>

      <Dialog open={modalActivo === 'anular'} onOpenChange={(open) => !open && handleCerrarModal()}>
        <DialogContent className="max-w-lg bg-pres-bg-card transition-colors">
          <DialogHeader>
            <DialogTitle className="text-pres-text transition-colors">
              Anular Obligación Presupuestal
            </DialogTitle>
            <DialogDescription className="text-pres-text-secondary transition-colors">
              Registrar anulación de la OP {opSeleccionada?.numero_op}
            </DialogDescription>
          </DialogHeader>
          {opSeleccionada && (
            <AnularOPForm
              op={opSeleccionada}
              onBack={handleCerrarModal}
              onSuccess={handleSuccessAccion}
            />
          )}
        </DialogContent>
      </Dialog>

      <ImportarOPsModal
        isOpen={mostrarImportar}
        onClose={handleCerrarImportar}
        onSuccess={handleCerrarImportar}
        vigenciaFiscal={vigenciaFiscal}
      />
    </div>
  );
}