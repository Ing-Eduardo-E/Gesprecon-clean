/**
 * Formulario para crear Obligación Presupuestal desde RP (modo manual)
 * REFACTORIZADO para cumplir regla 400 líneas máximo
 * Permite seleccionar un RP activo y crear una OP con los datos requeridos
 */
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';

import { useCrearObligacionDesdeRP } from '../../hooks/useObligaciones';
import type { CrearOPDesdeRP } from '../../services/obligacionesService';
import { useRPDisponibles } from '../hooks/useRPDisponibles';
import SelectorRP from './ui/SelectorRP';
import FormularioObligacion from './ui/FormularioObligacion';
import type { CuotaDisponible } from '../types/op.types';
import { parseSafeISODate, toISODateString } from '@/utils/dateUtils';
import { logger } from '@/utils/logger'

// Esquema de validación base (simplificado - sin campos de factura)
const crearOPSchema = z.object({
  rp_id: z.number({ message: 'Debe seleccionar un RP' }),
  cuota_cronograma_id: z.number().optional(),
  valor_obligacion: z.string()
    .min(1, 'El valor es requerido')
    .refine((val) => !isNaN(Number(val)) && Number(val) > 0, 'Debe ser un valor mayor a cero'),
  concepto_obligacion: z.string()
    .min(10, 'El concepto debe tener al menos 10 caracteres')
    .max(2000, 'El concepto no puede exceder 2000 caracteres'),
  fecha_expedicion: z.string()
    .min(1, 'La fecha de expedición es requerida'),
  periodo_causacion_inicio: z.string()
    .min(1, 'La fecha inicio es requerida'),
  periodo_causacion_fin: z.string()
    .min(1, 'La fecha fin es requerida'),
}).refine((data) => {
  if (data.periodo_causacion_inicio && data.periodo_causacion_fin) {
    return new Date(data.periodo_causacion_inicio) <= new Date(data.periodo_causacion_fin);
  }
  return true;
}, {
  message: "La fecha fin debe ser posterior a la fecha inicio",
  path: ["periodo_causacion_fin"],
});

type FormData = z.infer<typeof crearOPSchema>;

interface Props {
  onSuccess: () => void;
  onCancel: () => void;
}

export default function FormularioCrearDesdeRP({ onSuccess, onCancel }: Props) {
  const crearOPMutation = useCrearObligacionDesdeRP();
  const [cuotaSeleccionada, setCuotaSeleccionada] = useState<CuotaDisponible | null>(null);

  const form = useForm<FormData>({
    resolver: zodResolver(crearOPSchema),
    mode: 'onChange'
  });

  const { setValue } = form;

  // Hook personalizado para gestión de RPs
  const {
    rpsDisponibles,
    rpSeleccionado,
    cargandoRPs,
    handleSeleccionarRP
  } = useRPDisponibles(setValue);

  // Handler para cuando se selecciona una cuota del cronograma
  const handleSeleccionarCuota = (cuota: CuotaDisponible | null) => {
    setCuotaSeleccionada(cuota);

    if (cuota) {
      // Auto-completar campos del formulario con datos de la cuota
      setValue('cuota_cronograma_id', cuota.id, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      });
      setValue('valor_obligacion', cuota.valor_cuota.toString(), { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      });

      // Sugerir fechas basadas en la fecha programada de pago
      // Usar parseSafeISODate para evitar problemas de timezone
      const fechaPago = parseSafeISODate(cuota.fecha_pago_programada);

      if (fechaPago) {
        const primerDiaMes = new Date(fechaPago.getFullYear(), fechaPago.getMonth(), 1);
        const ultimoDiaMes = new Date(fechaPago.getFullYear(), fechaPago.getMonth() + 1, 0);

        // La fecha de expedición es la fecha de pago de la cuota
        setValue('fecha_expedicion', toISODateString(fechaPago) || '', { 
          shouldValidate: true, 
          shouldDirty: true, 
          shouldTouch: true 
        });
        setValue('periodo_causacion_inicio', toISODateString(primerDiaMes) || '', { 
          shouldValidate: true, 
          shouldDirty: true, 
          shouldTouch: true 
        });
        setValue('periodo_causacion_fin', toISODateString(ultimoDiaMes) || '', { 
          shouldValidate: true, 
          shouldDirty: true, 
          shouldTouch: true 
        });
      }
    } else {
      setValue('cuota_cronograma_id', undefined);
    }
  };

  const onSubmit = async (data: FormData) => {
    if (!rpSeleccionado) return;

    const payload: CrearOPDesdeRP = {
      rp_id: data.rp_id,
      cuota_cronograma_id: data.cuota_cronograma_id,
      valor_obligacion: data.valor_obligacion,
      concepto_obligacion: data.concepto_obligacion,
      fecha_expedicion: data.fecha_expedicion,
      periodo_causacion_inicio: data.periodo_causacion_inicio,
      periodo_causacion_fin: data.periodo_causacion_fin,
    };

    try {
      await crearOPMutation.mutateAsync(payload);
      toast.success('Obligación Presupuestal creada exitosamente');
      onSuccess();
    } catch (error: unknown) {
      logger.error('Error creando OP:', error);

      // Extraer mensaje de error específico del backend
      const errorMsg = error?.response?.data?.error || error?.message || 'Error desconocido';

      // Mostrar error específico si está relacionado con cuotas
      if (errorMsg.includes('cuota')) {
        toast.error(errorMsg, {
          description: 'Por favor verifique la cuota seleccionada e intente nuevamente'
        });
      } else if (errorMsg.includes('valor')) {
        toast.error(errorMsg, {
          description: 'Por favor verifique el valor ingresado'
        });
      } else {
        toast.error('Error al crear la obligación presupuestal', {
          description: errorMsg
        });
      }
    }
  };

  return (
    <div className="space-y-6 bg-pres-bg min-h-screen p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-pres-text">Nueva Obligación Presupuestal</h2>
          <p className="text-sm text-pres-text-secondary mt-1">
            Crear OP desde Registro Presupuestal (modo manual)
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={onCancel} className="gap-2">
          <X className="h-4 w-4" />
          Cancelar
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Panel izquierdo - Selección de RP */}
        <SelectorRP
          rpsDisponibles={rpsDisponibles}
          rpSeleccionado={rpSeleccionado}
          cargandoRPs={cargandoRPs}
          onSeleccionarRP={handleSeleccionarRP}
        />

        {/* Panel derecho - Formulario de OP */}
        <FormularioObligacion
          rpSeleccionado={rpSeleccionado}
          cuotaSeleccionada={cuotaSeleccionada}
          onSeleccionarCuota={handleSeleccionarCuota}
          form={form}
          isSubmitting={crearOPMutation.isPending}
          isError={crearOPMutation.isError}
          onSubmit={onSubmit}
          onCancel={onCancel}
        />
      </div>
    </div>
  );
}
