/**
 * Formulario para datos de la obligación presupuestal
 * Extraído de FormularioCrearDesdeRP.tsx para cumplir regla 400 líneas
 */
import type { UseFormReturn } from 'react-hook-form';
import { DollarSign, Calendar, User, AlertCircle, CheckCircle, FileText } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Separator } from '@/components/ui/separator';
import type { RPDisponible } from '../../../services/obligacionesService';
import { SelectorCuotaCronograma } from '../SelectorCuotaCronograma';
import type { CuotaDisponible } from '../../types/op.types';
import { FechaHabilPicker } from '@/modules/configuracion';

interface FormData {
  rp_id: number;
  cuota_cronograma_id?: number;
  valor_obligacion: string;
  concepto_obligacion: string;
  fecha_expedicion: string;
  periodo_causacion_inicio: string;
  periodo_causacion_fin: string;
}

interface FormularioObligacionProps {
  rpSeleccionado: RPDisponible | null;
  cuotaSeleccionada: CuotaDisponible | null;
  onSeleccionarCuota: (cuota: CuotaDisponible | null) => void;
  form: UseFormReturn<FormData>;
  isSubmitting: boolean;
  isError: boolean;
  onSubmit: (data: FormData) => void;
  onCancel: () => void;
}

export default function FormularioObligacion({
  rpSeleccionado,
  cuotaSeleccionada,
  onSeleccionarCuota,
  form,
  isSubmitting,
  isError,
  onSubmit,
  onCancel
}: FormularioObligacionProps) {
  const { register, handleSubmit, watch, setValue, formState: { errors, isValid } } = form;
  const valorObligacion = watch('valor_obligacion');

  if (!rpSeleccionado) {
    return (
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-green-600" />
            Datos de la Obligación
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-12 text-pres-text-muted">
            <FileText className="h-12 w-12 mx-auto mb-3 text-pres-text-muted" />
            <p>Seleccione un Registro Presupuestal</p>
            <p className="text-sm">para continuar con la creación de la OP</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="bg-pres-bg">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2">
          <FileText className="h-5 w-5 text-green-600" />
          Datos de la Obligación
        </CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Información del RP seleccionado */}
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <User className="h-3 w-3" />
                  <span className="text-sm font-medium">{rpSeleccionado.beneficiario_nombre}</span>
                </div>
                <div className="text-xs text-pres-text-secondary">
                  NIT: {rpSeleccionado.beneficiario_nit} | Contrato: {rpSeleccionado.numero_contrato}
                </div>
                <div className="text-xs text-green-700 dark:text-green-400 font-medium">
                  Saldo disponible: ${rpSeleccionado.saldo_disponible.toLocaleString()}
                </div>
              </div>
            </AlertDescription>
          </Alert>

          <Separator />

          {/* Selector de Cuota de Cronograma */}
          <div className="space-y-3">
            <SelectorCuotaCronograma
              rpId={rpSeleccionado.id}
              onSeleccionarCuota={onSeleccionarCuota}
              cuotaSeleccionadaId={cuotaSeleccionada?.id}
            />
            <Separator />
          </div>

          {/* Valor de la obligación */}
          <div>
            <Label htmlFor="valor_obligacion" className="flex items-center gap-2">
              <DollarSign className="h-4 w-4" />
              Valor de la Obligación *
            </Label>
            <Input
              id="valor_obligacion"
              type="number"
              step="0.01"
              placeholder="0.00"
              {...register('valor_obligacion')}
              className={errors.valor_obligacion ? 'border-red-500' : ''}
            />
            {errors.valor_obligacion && (
              <p className="text-xs text-red-500 mt-1">{errors.valor_obligacion.message}</p>
            )}
            {valorObligacion && !errors.valor_obligacion && (
              <p className="text-xs text-pres-text-muted mt-1">
                ${Number(valorObligacion).toLocaleString()} COP
              </p>
            )}
            {/* Validación en tiempo real: valor no puede exceder el valor de la cuota */}
            {cuotaSeleccionada && valorObligacion &&
              Number(valorObligacion) > cuotaSeleccionada.valor_cuota && (
                <Alert className="mt-2 border-yellow-500 bg-yellow-50 dark:bg-yellow-950/30">
                  <AlertCircle className="h-4 w-4 text-yellow-600 dark:text-yellow-400" />
                  <AlertDescription className="text-yellow-800 dark:text-yellow-300 text-xs">
                    El valor ingresado (${Number(valorObligacion).toLocaleString()})
                    excede el valor de la cuota seleccionada
                    (${cuotaSeleccionada.valor_cuota.toLocaleString()})
                  </AlertDescription>
                </Alert>
              )}
          </div>

          {/* Concepto */}
          <div>
            <Label htmlFor="concepto_obligacion">
              Concepto de la Obligación *
            </Label>
            <Textarea
              id="concepto_obligacion"
              rows={3}
              placeholder="DESCRIBA EL CONCEPTO DETALLADO DE LA OBLIGACIÓN..."
              {...register('concepto_obligacion', {
                onChange: (e) => {
                  e.target.value = e.target.value.toUpperCase()
                }
              })}
              className={`uppercase ${errors.concepto_obligacion ? 'border-red-500' : ''}`}
            />
            {errors.concepto_obligacion && (
              <p className="text-xs text-red-500 mt-1">{errors.concepto_obligacion.message}</p>
            )}
          </div>

          {/* Fecha de Expedición */}
          <div>
            <FechaHabilPicker
              label="Fecha de Expedición *"
              value={watch('fecha_expedicion') || ''}
              onChange={(val) => setValue('fecha_expedicion', val)}
              soloHabiles={true}
              error={errors.fecha_expedicion?.message}
            />
            <p className="text-xs text-pres-text-muted mt-1">Fecha oficial del documento OP</p>
          </div>

          {/* Período de causación */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <FechaHabilPicker
                label="Período Inicio *"
                value={watch('periodo_causacion_inicio') || ''}
                onChange={(val) => setValue('periodo_causacion_inicio', val)}
                soloHabiles={true}
                error={errors.periodo_causacion_inicio?.message}
              />
            </div>

            <div>
              <FechaHabilPicker
                label="Período Fin *"
                value={watch('periodo_causacion_fin') || ''}
                onChange={(val) => setValue('periodo_causacion_fin', val)}
                soloHabiles={true}
                error={errors.periodo_causacion_fin?.message}
              />
            </div>
          </div>

          {/* Botones de acción */}
          <div className="flex items-center justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={onCancel}>
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={!isValid || isSubmitting}
              className="gap-2"
            >
              {isSubmitting ? (
                <>
                  <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                  Creando...
                </>
              ) : (
                <>
                  <CheckCircle className="h-4 w-4" />
                  Crear Obligación
                </>
              )}
            </Button>
          </div>

          {/* Mensaje de error */}
          {isError && (
            <Alert className="border-red-500 bg-red-50 dark:bg-red-950/30">
              <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
              <AlertDescription className="text-red-700 dark:text-red-300">
                Error al crear la obligación presupuestal. Por favor verifique los datos e intente nuevamente.
              </AlertDescription>
            </Alert>
          )}
        </form>
      </CardContent>
    </Card>
  );
}