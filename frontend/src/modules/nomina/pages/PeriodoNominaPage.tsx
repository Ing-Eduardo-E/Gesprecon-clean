import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Badge } from '@/components/ui/badge';
import type { PeriodoNomina } from '../types';
import api from '@/services/api';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import { PeriodoNominaDetalleView } from './PeriodoNominaDetalleView';
import { PeriodoNominaListaView } from './PeriodoNominaListaView';
import type { CreateFormType } from './PeriodoNominaListaView';
import { AprobarNominaModal } from '../components/AprobarNominaModal';
import { getErrorMessage } from '@/utils/getErrorMessage';
import { toast } from 'sonner';
import { formatISODate } from '@/utils/dateUtils';

interface PeriodoNominaPageProps {
  onBack?: () => void;
}

const PeriodoNominaPage: React.FC<PeriodoNominaPageProps> = ({ onBack }) => {
  const { vigenciaActual } = useVigenciaContext();
  // CRÍTICO: NUNCA usar año del sistema como fallback.
  // VigenciaContext bloquea la UI hasta que vigenciaActual esté cargada,
  // por lo que vigenciaActual siempre es válida aquí.
  // Usar 0 como fallback hace el error visible (no silencioso).
  const vigenciaAnio = vigenciaActual?.anio ?? 0;

  const [selectedPeriodo, setSelectedPeriodo] = useState<PeriodoNomina | null>(null);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showActionDialog, setShowActionDialog] = useState(false);
  const [actionType, setActionType] = useState<'calcular' | 'aprobar' | 'cerrar' | 'reabrir'>('calcular');

  const [actionError, setActionError] = useState<string | null>(null);
  const [presupuestalWarnings, setPresupuestalWarnings] = useState<string[]>([]);
  const [showAprobarModal, setShowAprobarModal] = useState(false);
  const [createForm, setCreateForm] = useState({
    tipo_periodo: 'mensual',
    anio: vigenciaAnio,
    mes: new Date().getMonth() + 1,
    fecha_inicio: '',
    fecha_fin: '',
    fecha_pago: '',
    // Fecha única de expedición para documentos presupuestales (CDP y RP)
    fecha_expedicion_documentos: '',
  });
  const queryClient = useQueryClient();

  // El detail serializer del backend devuelve totales anidados en `resumen`,
  // mientras que el list serializer los expone en root. Esta función normaliza
  // el objeto para que los campos de totales siempre estén en root.
  const normalizarPeriodo = (raw: PeriodoNomina): PeriodoNomina => {
    const resumen = (raw as Record<string, unknown>).resumen as Record<string, number> | undefined;
    return {
      ...raw,
      total_empleados: resumen?.total_empleados ?? raw.total_empleados ?? 0,
      total_devengados: resumen?.total_devengados ?? raw.total_devengados ?? 0,
      total_deducciones: resumen?.total_deducciones ?? raw.total_deducciones ?? 0,
      // Backend usa 'total_neto' en resumen, el type espera 'total_neto_pagar'
      total_neto_pagar: resumen?.total_neto ?? resumen?.total_neto_pagar ?? raw.total_neto_pagar ?? 0,
    };
  };

  // Fetch periodos (filtrado por la vigencia activa)
  const { data: periodos, isLoading } = useQuery({
    queryKey: ['periodos', vigenciaAnio],
    queryFn: async () => {
      const response = await api.get('/nomina/periodos/', { params: { anio: vigenciaAnio } });
      const raw = response.data;
      // Normalizar respuesta paginada o array plano
      const items = Array.isArray(raw) ? raw : (raw.results ?? []);
      return { results: items, count: items.length };
    },
  });

  // Fetch nóminas del periodo seleccionado
  const { data: detalles } = useQuery({
    queryKey: ['detalle-nomina', selectedPeriodo?.id],
    queryFn: async () => {
      if (!selectedPeriodo) return null;
      const response = await api.get(`/nomina/periodos/${selectedPeriodo.id}/nominas/`);
      return response.data;
    },
    enabled: !!selectedPeriodo,
  });

  // Mutación para crear periodo
  const createPeriodoMutation = useMutation({
    mutationFn: async (data: Record<string, unknown>) => {
      const response = await api.post('/nomina/periodos/', data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['periodos', vigenciaAnio] });
      setShowCreateDialog(false);
      setCreateForm({
        tipo_periodo: 'mensual',
        anio: vigenciaAnio,
        mes: new Date().getMonth() + 1,
        fecha_inicio: '',
        fecha_fin: '',
        fecha_pago: '',
        fecha_expedicion_documentos: '',
      });
      toast.success('Periodo creado exitosamente');
    },
    onError: (error: unknown) => {
      toast.error('Error al crear periodo', {
        description: getErrorMessage(error),
      });
    },
  });

  // Mutación para reabrir un periodo (anula documentos en orden inverso)
  const reabrirMutation = useMutation({
    mutationFn: async (id: number) => {
      const response = await api.post(`/nomina/periodos/${id}/reabrir/`);
      return { data: response.data, periodoId: id };
    },
    onSuccess: async ({ periodoId }) => {
      try {
        const periodoActualizado = await api.get(`/nomina/periodos/${periodoId}/`);
        setSelectedPeriodo(normalizarPeriodo(periodoActualizado.data));
      } catch {
        // Fallback: al menos la lista se refresca
      }
      queryClient.invalidateQueries({ queryKey: ['periodos', vigenciaAnio] });
      queryClient.invalidateQueries({ queryKey: ['detalle-nomina', periodoId] });
      setActionError(null);
      setShowActionDialog(false);
    },
    onError: (error: unknown) => {
      setActionError(getErrorMessage(error));
    },
  });

  // Mutación para acciones (calcular, aprobar, cerrar)
  const actionMutation = useMutation({
    mutationFn: async ({ periodoId, action, body }: { periodoId: number; action: string; body?: Record<string, unknown> }) => {
      const response = await api.post(`/nomina/periodos/${periodoId}/${action}/`, body ?? {});
      return { data: response.data, periodoId };
    },
    onSuccess: async ({ data, periodoId }) => {
      // Refrescar el periodo para actualizar estado, totales y habilitación de botones
      try {
        const periodoActualizado = await api.get(`/nomina/periodos/${periodoId}/`);
        setSelectedPeriodo(normalizarPeriodo(periodoActualizado.data));
      } catch {
        // Si falla el refetch, al menos la lista se actualizará
      }
      queryClient.invalidateQueries({ queryKey: ['periodos', vigenciaAnio] });
      queryClient.invalidateQueries({ queryKey: ['detalle-nomina', periodoId] });
      setActionError(null);
      setShowActionDialog(false);
      
      // Mostrar advertencias de integración presupuestal
      const warns: string[] = data?.advertencias_presupuestal ?? [];
      setPresupuestalWarnings(warns);
      
      // Mostrar documentos generados exitosamente
      const docs: string[] = [];
      if (data?.ops_presupuestales?.length) {
        docs.push(`OP: ${data.ops_presupuestales.join(', ')}`);
      }
      if (data?.pps_presupuestales?.length) {
        docs.push(`PP: ${data.pps_presupuestales.join(', ')}`);
      }
      if (data?.comprobante_egreso) {
        docs.push(`Comprobante Egreso: #${data.comprobante_egreso}`);
      }
      if (data?.comprobante_pila) {
        docs.push(`Comprobante PILA: #${data.comprobante_pila}`);
      }
      if (docs.length > 0) {
        toast.success('Documentos generados', {
          description: docs.join(' | '),
          duration: 8000,
        });
      }
      // Avisar si la planilla PILA quedó pendiente de pago
      if (data?.planilla_pago_diferido) {
        toast.warning('Planilla PILA pendiente', {
          description: 'El comprobante PILA quedó en estado LIQUIDADO. Recuerde registrar el pago de la planilla cuando se realice.',
          duration: 10000,
        });
      }
    },
    onError: (error: unknown) => {
      setActionError(getErrorMessage(error));
    },
  });

  const handleAction = async (type: 'calcular' | 'aprobar' | 'cerrar' | 'reabrir') => {
    setActionError(null);
    setPresupuestalWarnings([]);
    setActionType(type);

    // Aprobar → abrir modal especializado con selector de RP Global
    if (type === 'aprobar') {
      setShowAprobarModal(true);
      return;
    }

    setShowActionDialog(true);
  };

  const confirmAction = (body?: Record<string, unknown>) => {
    if (!selectedPeriodo) return;
    if (actionType === 'reabrir') {
      reabrirMutation.mutate(selectedPeriodo.id);
    } else {
      actionMutation.mutate({
        periodoId: selectedPeriodo.id,
        action: actionType,
        body,
      });
    }
  };

  /** Confirmar aprobación con la fecha de expedición para OP y PP */
  const handleAprobarConfirm = (
    fechaExpedicion: string,
    planillaPagoDiferido: boolean,
    fechaPagoPlanilla?: string,
  ) => {
    if (!selectedPeriodo) return;
    setShowAprobarModal(false);
    const body: Record<string, unknown> = { fecha_expedicion_op_pp: fechaExpedicion };
    if (planillaPagoDiferido) {
      body.planilla_pago_diferido = true;
      if (fechaPagoPlanilla) body.fecha_pago_planilla = fechaPagoPlanilla;
    }
    actionMutation.mutate({
      periodoId: selectedPeriodo.id,
      action: 'aprobar',
      body,
    });
  };

  const isPending = actionMutation.isPending || reabrirMutation.isPending;

  const getEstadoBadge = (estado: string) => {
    // Cada entrada: "light dark" para bg, text y border
    const styles: Record<string, string> = {
      borrador:  'bg-blue-100   dark:bg-blue-900/40   text-blue-800   dark:text-blue-300   border-blue-200   dark:border-blue-700/60',
      calculado: 'bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-300 border-yellow-200 dark:border-yellow-700/60',
      aprobado:  'bg-green-100  dark:bg-green-900/40  text-green-800  dark:text-green-300  border-green-200  dark:border-green-700/60',
      pagado:    'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-800 dark:text-emerald-300 border-emerald-200 dark:border-emerald-700/60',
      cerrado:   'bg-slate-100  dark:bg-slate-700/60  text-slate-600  dark:text-slate-300  border-slate-200  dark:border-slate-600',
      anulado:   'bg-red-100    dark:bg-red-900/40    text-red-700    dark:text-red-300    border-red-200    dark:border-red-700/60',
    };
    const labels: Record<string, string> = {
      borrador:  'Borrador',
      calculado: 'Calculado',
      aprobado:  'Aprobado',
      pagado:    'Pagado',
      cerrado:   'Cerrado',
      anulado:   'Anulado',
    };
    return (
      <Badge variant="outline" className={styles[estado] ?? 'bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300'}>
        {labels[estado] ?? estado}
      </Badge>
    );
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(value);
  };

  const formatDate = (date: string) => {
    return formatISODate(date, {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  // Si hay un periodo seleccionado, mostrar vista de detalle
  if (selectedPeriodo) {
    return (
      <>
        <PeriodoNominaDetalleView
          selectedPeriodo={selectedPeriodo}
          onVolver={() => setSelectedPeriodo(null)}
          detalles={detalles}
          isPending={isPending}
          presupuestalWarnings={presupuestalWarnings}
          setPresupuestalWarnings={setPresupuestalWarnings}
          handleAction={handleAction}
          actionType={actionType}
          showActionDialog={showActionDialog}
          setShowActionDialog={setShowActionDialog}
          actionError={actionError}
          setActionError={setActionError}
          confirmAction={confirmAction}
          vigenciaAnio={vigenciaAnio}
          actionMutationIsPending={actionMutation.isPending}
          getEstadoBadge={getEstadoBadge}
          formatCurrency={formatCurrency}
          formatDate={formatDate}
          onConfirmarPagoSuccess={async () => {
            try {
              const periodoActualizado = await api.get(`/nomina/periodos/${selectedPeriodo.id}/`);
              setSelectedPeriodo(normalizarPeriodo(periodoActualizado.data));
            } catch {
              // fallback: la lista del periodo se refrescará de todas formas
            }
            queryClient.invalidateQueries({ queryKey: ['periodos', vigenciaAnio] });
            queryClient.invalidateQueries({ queryKey: ['detalle-nomina', selectedPeriodo.id] });
          }}
        />
        {/* Modal especializado para aprobar con selector de RP Global */}
        {showAprobarModal && (
          <AprobarNominaModal
            open={showAprobarModal}
            onOpenChange={setShowAprobarModal}
            periodo={selectedPeriodo}
            vigenciaAnio={vigenciaAnio}
            onConfirm={handleAprobarConfirm}
            isPending={actionMutation.isPending}
          />
        )}
      </>
    );
  }

  return (
    <PeriodoNominaListaView
      onBack={onBack}
      periodos={periodos}
      isLoading={isLoading}
      onSelectPeriodo={setSelectedPeriodo}
      showCreateDialog={showCreateDialog}
      setShowCreateDialog={setShowCreateDialog}
      createForm={createForm as CreateFormType}
      setCreateForm={setCreateForm as React.Dispatch<React.SetStateAction<CreateFormType>>}
      isCreating={createPeriodoMutation.isPending}
      onCreatePeriodo={() => createPeriodoMutation.mutate(createForm)}
      vigenciaAnio={vigenciaAnio}
      getEstadoBadge={getEstadoBadge}
      formatCurrency={formatCurrency}
      formatDate={formatDate}
    />
  );
}

export default PeriodoNominaPage;
