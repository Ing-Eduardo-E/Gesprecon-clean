import { Check, Info } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Separator } from '@/components/ui/separator';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import type { UseFormReturn } from 'react-hook-form';

interface FormData {
  concepto_personalizado?: string;
}

interface PlantillaObligacion {
  concepto_obligacion: string;
  tipo_operacion?: string;
}

interface DatosAdicionalesProps {
  form: UseFormReturn<FormData>;
  plantilla: PlantillaObligacion;
  isSubmitting: boolean;
  onSubmit: (data: FormData) => void;
  onCancel?: () => void;
}

export default function DatosAdicionales({
  form,
  plantilla,
  isSubmitting,
  onSubmit,
  onCancel
}: DatosAdicionalesProps) {
  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
        {/* Datos editables */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h4 className="font-medium text-pres-text">Datos Adicionales</h4>
            <div className="flex items-center gap-2 text-sm text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/30 px-3 py-1 rounded-full">
              <Info className="h-4 w-4" />
              <span>Los documentos soporte se verifican en el módulo de Contratación</span>
            </div>
          </div>

          {/* Concepto personalizado */}
          <FormField
            control={form.control}
            name="concepto_personalizado"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Concepto Personalizado (opcional)</FormLabel>
                <FormControl>
                  <Textarea
                    {...field}
                    placeholder="Si desea personalizar el concepto de la obligación..."
                    rows={3}
                  />
                </FormControl>
                <FormMessage />
                <p className="text-xs text-pres-text-muted">
                  Si se deja vacío, se usará: {plantilla.concepto_obligacion}
                </p>
              </FormItem>
            )}
          />
        </div>

        <Separator />

        {/* Botones de acción */}
        <div className="flex items-center justify-end gap-3">
          {onCancel && (
            <Button
              type="button"
              variant="outline"
              onClick={onCancel}
              disabled={isSubmitting}
            >
              Cancelar
            </Button>
          )}

          <Button
            type="submit"
            disabled={isSubmitting}
            className="gap-2"
          >
            {isSubmitting ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                Creando OP...
              </>
            ) : (
              <>
                <Check className="h-4 w-4" />
                Crear Obligación
              </>
            )}
          </Button>
        </div>
      </form>
    </Form>
  );
}