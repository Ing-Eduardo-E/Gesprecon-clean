/**
 * VincularEmpleadoModal
 * Modal de 2 pasos para vincular un Beneficiario (tipo=EMPLEADO) al módulo de nómina.
 *
 * Paso 1 — Seleccionar beneficiario: muestra la lista de beneficiarios tipo=EMPLEADO
 *           que aún no tienen registro de nómina.
 * Paso 2 — Datos laborales: formulario con los campos laborales requeridos por nómina.
 */
import React, { useState } from 'react';
import { CentroCostoSelector } from '@/components/selectors/CentroCostoSelector';
import { VincularLaboralFields } from './VincularLaboralFields';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Search,
  UserCheck,
  ArrowRight,
  ArrowLeft,
  Loader2,
  AlertCircle,
  CheckCircle2,
  User,
} from 'lucide-react';
import api from '@/services/api';

// ─── Tipos ────────────────────────────────────────────────────────────────────

interface BeneficiarioDisponible {
  id: number;
  tipo_identificacion: string;
  numero_identificacion: string;
  primer_nombre: string;
  segundo_nombre?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  nombre_completo: string;
  email?: string;
  telefono?: string;
  cargo?: string;
}

interface CatalogoItem {
  id: number;
  codigo: string;
  codigo_pila?: string | null;
  nombre: string;
  nombre_corto?: string | null;
  display_nombre?: string;
  /** AFP: PRIVADO | PUBLICO */
  tipo?: string;
  /** FondoCesantias */
  es_fna?: boolean;
  /** CajaCompensacion */
  departamento?: string | null;
  codigo_departamento?: string | null;
}

// ─── Schema Zod para datos laborales ──────────────────────────────────────────

const laboralSchema = z.object({
  codigo: z.string().min(1, 'Código requerido'),
  cargo: z.string().min(2, 'Cargo requerido'),
  fecha_ingreso: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Fecha inválida (YYYY-MM-DD)'),
  salario_base: z
    .string()
    .min(1, 'Salario requerido')
    .refine((v) => !isNaN(parseFloat(v.replace(/,/g, ''))) && parseFloat(v.replace(/,/g, '')) > 0, {
      message: 'Salario debe ser mayor a cero',
    }),
  tipo_contrato: z.string().min(1, 'Tipo de contrato requerido'),
  tipo_salario: z.string().min(1, 'Tipo de salario requerido'),
  clase_riesgo_arl: z.string().min(1, 'Clase de riesgo ARL requerida'),
  area: z.string().optional(),
  // El backend recibe el CÓDIGO del CC (string), no el ID (integer)
  // Campo: centro_costo_codigo → EmpleadoVincularSerializer.validate() lo resuelve al objeto
  centro_costo_codigo: z.string().optional(),
  eps_id: z.string().optional(),
  fondo_pension_id: z.string().optional(),
  fondo_cesantias_id: z.string().optional(),
  caja_compensacion_id: z.string().optional(),
  arl_id: z.string().optional(),
});

type LaboralData = z.infer<typeof laboralSchema>;

// ─── Hooks de catálogos ────────────────────────────────────────────────────────

function useCatalogosBasicos(enabled = true) {
  return useQuery({
    queryKey: ['nomina', 'catalogos-basicos'],
    queryFn: async () => {
      const [eps, pension, cesantias, cajas, arl] = await Promise.all([
        api.get('/nomina/catalogos/eps/').then((r) => r.data),
        api.get('/nomina/catalogos/fondos-pension/').then((r) => r.data),
        api.get('/nomina/catalogos/fondos-cesantias/').then((r) => r.data),
        api.get('/nomina/catalogos/cajas-compensacion/').then((r) => r.data),
        api.get('/nomina/catalogos/arl/').then((r) => r.data),
      ]);
      return {
        eps: (eps.results ?? eps) as CatalogoItem[],
        pension: (pension.results ?? pension) as CatalogoItem[],
        cesantias: (cesantias.results ?? cesantias) as CatalogoItem[],
        cajas: (cajas.results ?? cajas) as CatalogoItem[],
        arl: (arl.results ?? arl) as CatalogoItem[],
      };
    },
    staleTime: 1000 * 60 * 30,
    enabled,
  });
}

// ─── Props ────────────────────────────────────────────────────────────────────

interface VincularEmpleadoModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

// ─── Componente ───────────────────────────────────────────────────────────────

export const VincularEmpleadoModal: React.FC<VincularEmpleadoModalProps> = ({
  open,
  onClose,
  onSuccess,
}) => {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const esEICE = (user?.empresa as { tipo?: string } | undefined)?.tipo === 'EICE';
  const [step, setStep] = useState<1 | 2>(1);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<BeneficiarioDisponible | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);

  // ── Paso 1: beneficiarios disponibles ────────────────────────────────────
  const { data: disponibles, isLoading: loadingDisponibles } = useQuery({
    queryKey: ['nomina', 'empleados', 'disponibles', search],
    queryFn: async () => {
      const params = search ? `?search=${encodeURIComponent(search)}` : '';
      const res = await api.get(`/nomina/empleados/disponibles/${params}`);
      return res.data.results as BeneficiarioDisponible[];
    },
    enabled: open,
  });

  // ── Paso 2: catálogos ─────────────────────────────────────────────────────
  const { data: catalogos } = useCatalogosBasicos(open);

  // ── Formulario datos laborales ────────────────────────────────────────────
  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
    reset,
  } = useForm<LaboralData>({ resolver: zodResolver(laboralSchema) });

  // ── Mutación vincular ─────────────────────────────────────────────────────
  const vincularMutation = useMutation({
    mutationFn: async (data: LaboralData) => {
      if (!selected) throw new Error('No hay beneficiario seleccionado');
      const payload = {
        beneficiario_id: selected.id,
        codigo: data.codigo,
        cargo: data.cargo,
        fecha_ingreso: data.fecha_ingreso,
        salario_base: parseFloat(data.salario_base.replace(/,/g, '')),
        tipo_contrato: data.tipo_contrato,
        tipo_salario: data.tipo_salario,
        clase_riesgo_arl: data.clase_riesgo_arl,
        area: data.area || '',
        // CC solo aplica para EICE; para PUBLICA enviar vacío (el backend lo ignora)
        centro_costo_codigo: esEICE ? (data.centro_costo_codigo || '') : '',
        eps_id: data.eps_id ? parseInt(data.eps_id) : null,
        fondo_pension_id: data.fondo_pension_id ? parseInt(data.fondo_pension_id) : null,
        fondo_cesantias_id: data.fondo_cesantias_id ? parseInt(data.fondo_cesantias_id) : null,
        caja_compensacion_id: data.caja_compensacion_id
          ? parseInt(data.caja_compensacion_id)
          : null,
        arl_id: data.arl_id ? parseInt(data.arl_id) : null,
      };
      const res = await api.post('/nomina/empleados/vincular/', payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['empleados'] });
      queryClient.invalidateQueries({ queryKey: ['nomina'] });
      onSuccess();
      handleClose();
    },
    onError: (err: unknown) => {
      let msg: string = 'Error al vincular el empleado';
      if (err instanceof Error && 'response' in err) {
        const data = (err as { response?: { data?: Record<string, unknown> } }).response?.data
        if (data) {
          const nfe = data.non_field_errors;
          if (Array.isArray(nfe) && nfe.length > 0) msg = String(nfe[0]);
          else if (typeof data.detail === 'string') msg = data.detail;
          else {
            const firstVal = Object.values(data)[0];
            if (firstVal != null) msg = Array.isArray(firstVal) ? String(firstVal[0]) : String(firstVal);
          }
        }
      }
      setServerError(msg);
    },
  });

  // ── Helpers ───────────────────────────────────────────────────────────────
  const handleClose = () => {
    setStep(1);
    setSearch('');
    setSelected(null);
    setServerError(null);
    reset();
    onClose();
  };

  const handleSelectBeneficiario = (b: BeneficiarioDisponible) => {
    setSelected(b);
    // Pre-llenar campos desde el registro de Beneficiarios
    setValue('codigo', b.numero_identificacion);
    if (b.cargo) setValue('cargo', b.cargo);
    setStep(2);
  };

  const onSubmit = (data: LaboralData) => {
    setServerError(null);
    vincularMutation.mutate(data);
  };

  // ─── Render ───────────────────────────────────────────────────────────────
  return (
    <Dialog open={open} onOpenChange={(o) => !o && handleClose()}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <UserCheck className="h-5 w-5 text-nomin-accent-copper dark:text-nomin-accent-copper" />
            {step === 1 ? 'Seleccionar empleado' : 'Datos laborales'}
          </DialogTitle>
          <DialogDescription>
            {step === 1
              ? 'Elige un beneficiario de tipo Empleado o Aprendiz para vincular a nómina'
              : `Completa los datos laborales de ${selected?.nombre_completo}`}
          </DialogDescription>
        </DialogHeader>

        {/* ── Indicador de pasos ── */}
        <div className="flex items-center gap-2 text-xs text-nomina-text-muted dark:text-nomina-text-muted">
          <span
            className={`flex items-center gap-1 font-medium ${step === 1 ? 'text-nomin-accent-copper dark:text-nomin-accent-copper' : 'text-nomina-text-muted'}`}
          >
            <span
              className={`w-5 h-5 rounded-full flex items-center justify-center text-xs ${step === 1 ? 'bg-nomin-accent-copper text-white' : 'bg-green-500 text-white'}`}
            >
              {step === 1 ? '1' : <CheckCircle2 className="h-3 w-3" />}
            </span>
            Seleccionar
          </span>
          <ArrowRight className="h-3 w-3" />
          <span
            className={`flex items-center gap-1 font-medium ${step === 2 ? 'text-nomin-accent-copper dark:text-nomin-accent-copper' : 'text-nomina-text-muted'}`}
          >
            <span
              className={`w-5 h-5 rounded-full flex items-center justify-center text-xs ${step === 2 ? 'bg-nomin-accent-copper text-white' : 'bg-slate-200 dark:bg-slate-700'}`}
            >
              2
            </span>
            Datos laborales
          </span>
        </div>

        {/* ════ PASO 1: Seleccionar beneficiario ════ */}
        {step === 1 && (
          <div className="space-y-3">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-nomina-text-muted" />
              <Input
                placeholder="Buscar por nombre o documento…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-9"
              />
            </div>

            <ScrollArea className="h-72 rounded-md border">
              {loadingDisponibles ? (
                <div className="flex items-center justify-center h-full py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-blue-500" />
                </div>
              ) : !disponibles?.length ? (
                <div className="flex flex-col items-center justify-center h-full py-8 text-center px-6">
                  <User className="h-10 w-10 text-slate-300 dark:text-nomina-text-secondary mb-2" />
                  <p className="text-sm font-medium text-nomina-text-secondary dark:text-nomina-text-muted">
                    {search ? 'Sin resultados' : 'No hay empleados disponibles'}
                  </p>
                  <p className="text-xs text-nomina-text-muted dark:text-nomina-text-muted mt-1">
                    {search
                      ? 'Intenta con otro término'
                      : 'Todos los beneficiarios tipo Empleado/Aprendiz ya están vinculados a nómina o no existen aún'}
                  </p>
                </div>
              ) : (
                <div className="p-2 space-y-1">
                  {disponibles.map((b) => (
                    <button
                      key={b.id}
                      onClick={() => handleSelectBeneficiario(b)}
                      className="w-full flex items-center gap-3 px-3 py-2.5 rounded-md text-left hover:bg-nomin-accent-copper/10 dark:hover:bg-blue-950/30 border border-transparent hover:border-nomin-accent-copper/30 dark:hover:border-blue-800 transition-colors group"
                    >
                      <div className="w-9 h-9 rounded-full bg-nomina-bg-inset dark:bg-slate-800 flex items-center justify-center flex-shrink-0 text-nomina-text-muted group-hover:bg-blue-100 dark:group-hover:bg-blue-900/50 group-hover:text-nomin-accent-copper">
                        <User className="h-4 w-4" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-sm text-nomina-text dark:text-slate-100 truncate">
                          {b.nombre_completo}
                        </p>
                        <p className="text-xs text-nomina-text-muted dark:text-nomina-text-muted">
                          {b.tipo_identificacion} {b.numero_identificacion}
                          {b.email && ` · ${b.email}`}
                        </p>
                      </div>
                      <ArrowRight className="h-4 w-4 text-slate-300 group-hover:text-blue-500 flex-shrink-0" />
                    </button>
                  ))}
                </div>
              )}
            </ScrollArea>
          </div>
        )}

        {/* ════ PASO 2: Datos laborales ════ */}
        {step === 2 && selected && (
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {/* Empleado seleccionado */}
            <div className="flex items-center gap-3 px-3 py-2.5 rounded-lg bg-nomin-accent-copper/10 dark:bg-nomin-accent-copper/10/20 border border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50">
              <UserCheck className="h-5 w-5 text-nomin-accent-copper dark:text-nomin-accent-copper flex-shrink-0" />
              <div>
                <p className="font-medium text-sm text-blue-800 dark:text-nomina-text">
                  {selected.nombre_completo}
                </p>
                <p className="text-xs text-nomin-accent-copper/70 dark:text-nomin-accent-copper/70">
                  {selected.tipo_identificacion} {selected.numero_identificacion}
                </p>
              </div>
            </div>

            {serverError && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>{serverError}</AlertDescription>
              </Alert>
            )}

            <VincularLaboralFields
              register={register}
              errors={errors}
              setValue={setValue}
              watch={watch}
              catalogos={catalogos}
              esEICE={esEICE}
              selected={selected}
            />

            <DialogFooter className="gap-2">
              <Button
                type="button"
                variant="ghost"
                onClick={() => {
                  setStep(1);
                  setSelected(null);
                  setServerError(null);
                }}
              >
                <ArrowLeft className="h-4 w-4 mr-1" />
                Cambiar empleado
              </Button>
              <Button
                type="submit"
                disabled={vincularMutation.isPending}
                className="bg-nomin-accent-copper hover:bg-blue-700 text-white"
              >
                {vincularMutation.isPending ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Vinculando…
                  </>
                ) : (
                  <>
                    <UserCheck className="h-4 w-4 mr-2" />
                    Vincular a nómina
                  </>
                )}
              </Button>
            </DialogFooter>
          </form>
        )}

        {/* Footer paso 1 */}
        {step === 1 && (
          <DialogFooter>
            <Button variant="outline" onClick={handleClose}>
              Cancelar
            </Button>
          </DialogFooter>
        )}
      </DialogContent>
    </Dialog>
  );
};

export default VincularEmpleadoModal;
