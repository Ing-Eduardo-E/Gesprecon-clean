import React, { useEffect } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { FechaHabilPicker } from '@/modules/configuracion';
import { z as zod } from 'zod';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { SelectorBeneficiario, TipoBeneficiario } from '@/modules/beneficiarios';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import {
  Save,
  X,
  CreditCard,
  Calendar,
  Clock,
  AlertCircle,
  Loader2,
  DollarSign
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';
import { useNominaPeriodos } from '../hooks/useNominaPeriodos';
import { TIPO_NOVEDAD_OPCIONES, Novedad } from '../types/novedad.types';

const novedadSchema = zod.object({
  periodo: zod.coerce.number().min(1, "Debe seleccionar un periodo"),
  empleado: zod.coerce.number().min(1, "Debe seleccionar un empleado"),
  tipo: zod.string().min(1, "Debe seleccionar un tipo de novedad"),
  fecha_inicio: zod.string().optional().nullable(),
  fecha_fin: zod.string().optional().nullable(),
  cantidad: zod.coerce.number().default(0),
  valor: zod.coerce.number().default(0),
  observaciones: zod.string().optional().nullable(),
  referencia_soporte: zod.string().optional().nullable(),
});

type NovedadFormData = zod.TypeOf<typeof novedadSchema>;

interface NovedadFormProps {
  novedad?: Novedad;
  periodoId?: number;
  empleadoId?: number;
  onSubmit: (data: NovedadFormData) => Promise<void>;
  onCancel: () => void;
}

const NovedadForm: React.FC<NovedadFormProps> = ({
  novedad,
  periodoId,
  empleadoId,
  onSubmit,
  onCancel
}) => {
  const { periodos, loading: loadingPeriodos } = useNominaPeriodos();

  const {
    register,
    handleSubmit,
    watch,
    control,
    reset,
    formState: { errors, isSubmitting }
  } = useForm<NovedadFormData>({
    resolver: zodResolver(novedadSchema) as ReturnType<typeof zodResolver<NovedadFormData>>,
    defaultValues: {
      periodo: periodoId || 0,
      empleado: empleadoId || 0,
      tipo: '',
      cantidad: 0,
      valor: 0,
      observaciones: '',
      referencia_soporte: '',
    }
  });

  useEffect(() => {
    if (novedad) {
      reset({
        periodo: novedad.periodo,
        empleado: novedad.empleado,
        tipo: novedad.tipo,
        fecha_inicio: novedad.fecha_inicio,
        fecha_fin: novedad.fecha_fin,
        cantidad: novedad.cantidad,
        valor: novedad.valor,
        observaciones: novedad.observaciones,
        referencia_soporte: novedad.referencia_soporte,
      });
    }
  }, [novedad, reset]);

  const onFormSubmit = async (data: NovedadFormData) => {
    try {
      await onSubmit(data);
      toast.success(novedad ? "Novedad actualizada" : "Novedad creada exitosamente");
    } catch (error) {
      toast.error("Error al procesar la novedad");
    }
  };

  const tipoActual = watch('tipo');

  // Determinar si mostrar campo 'cantidad' o 'valor' según el tipo
  const usaCantidad = ['HED', 'HEN', 'HEDD', 'HEDN', 'RN', 'RDF', 'VAC', 'LR', 'LNR', 'SUS'].includes(tipoActual);
  const usaValor = ['COM', 'BON', 'VIA', 'IEG', 'LMA', 'LPA'].includes(tipoActual);

  return (
    <form onSubmit={handleSubmit(onFormSubmit)} className="space-y-6 max-w-4xl mx-auto bg-pres-bg min-h-screen p-6">
      <Card className="border-none shadow-md overflow-hidden bg-white/80 backdrop-blur-sm">
        <div className="h-2 bg-indigo-600" />
        <CardHeader className="bg-slate-50/50 border-b">
          <CardTitle className="text-xl font-bold flex items-center gap-2">
            <Clock className="h-5 w-5 text-indigo-600" />
            Registro de Novedad de Nómina
          </CardTitle>
          <CardDescription>
            Registre horas extras, recargos, bonificaciones o licencias para el empleado.
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

            <div className="space-y-2">
              <Label htmlFor="periodo">Periodo de Nómina *</Label>
              <Controller
                name="periodo"
                control={control}
                render={({ field }) => (
                  <Select
                    onValueChange={(val) => field.onChange(Number(val))}
                    value={field.value ? String(field.value) : undefined}
                    disabled={!!periodoId || loadingPeriodos}
                  >
                    <SelectTrigger className={cn(errors.periodo && "border-destructive")}>
                      <SelectValue placeholder="Seleccione el periodo" />
                    </SelectTrigger>
                    <SelectContent>
                      {periodos.filter(p => p.estado === 'ABIERTA').map(p => (
                        <SelectItem key={p.id} value={String(p.id)}>
                          {p.mes}/{p.anio} - {p.estado}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
              {errors.periodo && <p className="text-xs text-destructive">{errors.periodo.message}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="empleado">Empleado *</Label>
              <Controller
                name="empleado"
                control={control}
                render={({ field }) => (
                  <SelectorBeneficiario
                    label=""
                    value={null}
                    onChange={(b: { id?: number } | null) => field.onChange(b?.id || 0)}
                    tiposBeneficiario={[TipoBeneficiario.EMPLEADO]}
                    disabled={!!empleadoId}
                  />
                )}
              />
              {errors.empleado && <p className="text-xs text-destructive">{errors.empleado.message}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="tipo">Tipo de Novedad *</Label>
              <Controller
                name="tipo"
                control={control}
                render={({ field }) => (
                  <Select onValueChange={field.onChange} value={field.value}>
                    <SelectTrigger className={cn(errors.tipo && "border-destructive")}>
                      <SelectValue placeholder="Seleccione el tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {TIPO_NOVEDAD_OPCIONES.map(opt => (
                        <SelectItem key={opt.value} value={opt.value}>
                          {opt.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
              {errors.tipo && <p className="text-xs text-destructive">{errors.tipo.message}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="referencia_soporte">Referencia / Soporte</Label>
              <div className="relative">
                <CreditCard className="absolute left-3 top-3 h-4 w-4 text-nomina-text-muted" />
                <Input
                  {...register('referencia_soporte')}
                  className="pl-10"
                  placeholder="Ej: Radicado, No. Incapacidad"
                />
              </div>
            </div>

            <div className="space-y-2">
              <FechaHabilPicker
                label="Fecha Inicio (Opcional)"
                value={watch('fecha_inicio') || ''}
                onChange={(val) => setValue('fecha_inicio', val)}
                soloHabiles={false}
              />
            </div>

            <div className="space-y-2">
              <FechaHabilPicker
                label="Fecha Fin (Opcional)"
                value={watch('fecha_fin') || ''}
                onChange={(val) => setValue('fecha_fin', val)}
                soloHabiles={false}
              />
            </div>

            {usaCantidad && (
              <div className="space-y-2">
                <Label htmlFor="cantidad">Cantidad (Horas / Días) *</Label>
                <div className="relative">
                  <Clock className="absolute left-3 top-3 h-4 w-4 text-nomina-text-muted" />
                  <Input
                    type="number"
                    step="0.01"
                    {...register('cantidad')}
                    className="pl-10"
                  />
                </div>
              </div>
            )}

            {usaValor && (
              <div className="space-y-2">
                <Label htmlFor="valor">Valor ($) *</Label>
                <div className="relative">
                  <DollarSign className="absolute left-3 top-3 h-4 w-4 text-nomina-text-muted" />
                  <Input
                    type="number"
                    step="0.01"
                    {...register('valor')}
                    className="pl-10"
                  />
                </div>
              </div>
            )}

            <div className="md:col-span-2 space-y-2">
              <Label htmlFor="observaciones">Observaciones</Label>
              <Textarea
                {...register('observaciones')}
                placeholder="Detalle de la novedad..."
                rows={3}
              />
            </div>
          </div>

          <div className="mt-8 flex justify-end gap-3 border-t pt-6">
            <Button
              type="button"
              variant="outline"
              onClick={onCancel}
              className="flex items-center gap-2"
            >
              <X className="h-4 w-4" />
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting}
              className="bg-indigo-600 hover:bg-indigo-700 text-white flex items-center gap-2"
            >
              {isSubmitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Save className="h-4 w-4" />
              )}
              {novedad ? 'Actualizar Novedad' : 'Registrar Novedad'}
            </Button>
          </div>
        </CardContent>
      </Card>

      {Object.keys(errors).length > 0 && (
        <div className="bg-destructive/10 p-4 rounded-lg flex items-center gap-3 text-destructive border border-destructive/20">
          <AlertCircle className="h-5 w-5" />
          <p className="text-sm font-medium">Por favor corrija los errores en el formulario para continuar.</p>
        </div>
      )}
    </form>
  );
};

export default NovedadForm;