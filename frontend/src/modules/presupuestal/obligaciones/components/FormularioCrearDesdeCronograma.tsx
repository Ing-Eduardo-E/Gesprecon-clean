/**
 * Formulario para crear OP desde cronograma de pagos (modo asistido)
 * REFACTORIZADO para cumplir regla 400 líneas máximo
 */
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { X, AlertTriangle, FileText } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';

import { useValidacionCuota } from '../hooks/useValidacionCuota';
import { type CuotaListaOP } from '../../hooks/useObligaciones';
import type { ObligacionDetalle } from '../../services/obligacionesService';
import InformacionCronograma from './ui/InformacionCronograma';
import ValidacionCuota from './ui/ValidacionCuota';
import DatosHeredados from './ui/DatosHeredados';
import DatosAdicionales from './ui/DatosAdicionales';

const schema = z.object({
  concepto_personalizado: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

interface FormularioCrearDesdeCronogramaProps {
  cuota: CuotaListaOP;
  onSuccess?: (opCreada: ObligacionDetalle) => void;
  onCancel?: () => void;
}

export default function FormularioCrearDesdeCronograma({
  cuota,
  onSuccess,
  onCancel
}: FormularioCrearDesdeCronogramaProps) {
  const form = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      concepto_personalizado: '',
    },
  });

  // Hook personalizado para validación y lógica de cuota
  const {
    plantilla,
    loadingPlantilla,
    errorPlantilla,
    mostrarValidacion,
    crearOP,
    onSubmit: handleSubmit
  } = useValidacionCuota(cuota);

  const onSubmit = (data: FormData) => {
    handleSubmit(data);
    if (onSuccess) {
      crearOP.mutate({
        cronograma_cuota_id: cuota.id,
        ...data,
      }, {
        onSuccess: (opCreada) => {
          onSuccess(opCreada);
        },
      });
    }
  };

  if (loadingPlantilla) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center h-64">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-2"></div>
            <p className="text-pres-text-muted">Cargando datos del cronograma...</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (errorPlantilla || !plantilla) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center h-64">
          <div className="text-center">
            <AlertTriangle className="h-12 w-12 text-red-500 mx-auto mb-2" />
            <p className="text-red-600 dark:text-red-400">Error al cargar datos del cronograma</p>
            {onCancel && (
              <Button variant="outline" onClick={onCancel} className="mt-4">
                Volver
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    );
  }

  const validacion = plantilla.validacion;

  return (
    <div className="space-y-6 bg-pres-bg min-h-screen p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold">Crear OP desde Cronograma</h2>
          <p className="text-sm text-pres-text-muted">
            Generación asistida con datos pre-llenados
          </p>
        </div>
        {onCancel && (
          <Button
            variant="outline"
            size="sm"
            onClick={onCancel}
            className="h-8 w-8 p-0 hover:bg-red-50 dark:hover:bg-red-950/30 hover:border-red-300 dark:hover:border-red-700"
            title="Cerrar formulario"
          >
            <X className="h-4 w-4" />
          </Button>
        )}
      </div>

      {/* Información de la cuota */}
      <InformacionCronograma cuota={cuota} />

      {/* Validación de la cuota */}
      {mostrarValidacion && (
        <ValidacionCuota validacion={validacion} onCancel={onCancel} />
      )}

      {/* Formulario - solo si la validación permite crear */}
      {validacion.puede_crear && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Datos de la Obligación
            </CardTitle>
          </CardHeader>
          <CardContent>
            {/* Datos pre-llenados (solo lectura) */}
            <DatosHeredados plantilla={plantilla} />

            <Separator />

            {/* Datos editables */}
            <DatosAdicionales
              form={form}
              plantilla={plantilla}
              isSubmitting={crearOP.isPending}
              onSubmit={onSubmit}
              onCancel={onCancel}
            />
          </CardContent>
        </Card>
      )}
    </div>
  );
}