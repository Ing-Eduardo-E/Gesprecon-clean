/**
 * Modal para crear contrato desde Registro Presupuestal
 * Componente de integración principal entre módulo presupuestal y contratación
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Checkbox } from '@/components/ui/checkbox';
import { Loader2, FileText, AlertCircle, CheckCircle2 } from 'lucide-react';
import { useCrearDesdeRP, useValidarRP } from '../hooks/useContratos';
import type { CrearDesdeRPData } from '../types/contrato.types';
import { logger } from '@/utils/logger'

// ============================================================================
// Schema de validación
// ============================================================================

const crearDesdeRPSchema = z.object({
  rp_id: z.number().int().positive(),
  supervisor_id: z.number().int().positive().optional(),
  datos_adicionales: z.object({
    plazo_dias: z.number().int().positive().min(1).max(3650),
    plazo_meses: z.number().int().positive().min(1).max(120).optional(),
    lugar_ejecucion: z.string().min(3, 'Mínimo 3 caracteres').max(200),
    descripcion_necesidad: z.string().min(10, 'Mínimo 10 caracteres'),
    justificacion_tecnica: z.string().optional(),
    justificacion_legal: z.string().optional(),
    justificacion_economica: z.string().optional(),
    fecha_inicio: z.string().optional(),
  }),
  generar_documentos: z.boolean().default(true),
});

type FormData = z.infer<typeof crearDesdeRPSchema>;

// ============================================================================
// Props del componente
// ============================================================================

interface CrearDesdeRPModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  rpId: number;
  rpNumero?: string;
  rpObjeto?: string;
  rpValor?: string;
}

// ============================================================================
// Componente Principal
// ============================================================================

export function CrearDesdeRPModal({
  open,
  onOpenChange,
  rpId,
  rpNumero,
  rpObjeto,
  rpValor,
}: CrearDesdeRPModalProps) {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState<'validacion' | 'form' | 'confirmacion'>('validacion');

  // Hooks
  const { data: validacion, isLoading: validando } = useValidarRP(rpId);
  const crearMutation = useCrearDesdeRP();

  // Form
  const form = useForm<FormData>({
    resolver: zodResolver(crearDesdeRPSchema),
    defaultValues: {
      rp_id: rpId,
      supervisor_id: undefined,
      datos_adicionales: {
        plazo_dias: 180,
        plazo_meses: 6,
        lugar_ejecucion: '',
        descripcion_necesidad: rpObjeto || '',
        justificacion_tecnica: '',
        justificacion_legal: '',
        justificacion_economica: '',
        fecha_inicio: '',
      },
      generar_documentos: true,
    },
  });

  // =========================================================================
  // Handlers
  // =========================================================================

  const handleSubmit = async (data: FormData) => {
    try {
      const resultado = await crearMutation.mutateAsync(data);

      // Navegar al detalle del contrato creado
      onOpenChange(false);
      navigate(`/contratacion/contratos/${resultado.data.contrato.id}`);
    } catch (error) {
      // Error manejado por el hook
      logger.error('Error al crear contrato:', error);
    }
  };

  const handleNext = () => {
    if (currentStep === 'validacion') {
      setCurrentStep('form');
    }
  };

  const handleClose = () => {
    if (!crearMutation.isPending) {
      onOpenChange(false);
      setCurrentStep('validacion');
      form.reset();
    }
  };

  // =========================================================================
  // Renderizado condicional según step
  // =========================================================================

  const renderContent = () => {
    // Step 1: Validación automática del RP
    if (currentStep === 'validacion') {
      if (validando) {
        return (
          <div className="flex flex-col items-center justify-center py-8 space-y-4">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
            <p className="text-sm text-muted-foreground">Validando Registro Presupuestal...</p>
          </div>
        );
      }

      if (!validacion) {
        return (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              No se pudo validar el Registro Presupuestal. Intente nuevamente.
            </AlertDescription>
          </Alert>
        );
      }

      return (
        <div className="space-y-4">
          {/* Información del RP */}
          <div className="rounded-lg border p-4 space-y-2">
            <h4 className="font-medium">Registro Presupuestal</h4>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div>
                <span className="text-muted-foreground">Número:</span>
                <p className="font-medium">{rpNumero}</p>
              </div>
              <div>
                <span className="text-muted-foreground">Valor:</span>
                <p className="font-medium">{rpValor}</p>
              </div>
              <div className="col-span-2">
                <span className="text-muted-foreground">Objeto:</span>
                <p className="text-sm mt-1">{rpObjeto}</p>
              </div>
            </div>
          </div>

          {/* Resultado de validación */}
          {validacion.valido ? (
            <Alert className="border-green-200 bg-green-50">
              <CheckCircle2 className="h-4 w-4 text-green-600" />
              <AlertDescription className="text-green-800">
                El RP cumple con todos los requisitos para crear un contrato.
              </AlertDescription>
            </Alert>
          ) : (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                <div className="space-y-2">
                  <p className="font-medium">El RP no puede ser usado para crear contrato:</p>
                  <ul className="list-disc list-inside space-y-1">
                    {validacion.errores.map((error, i) => (
                      <li key={i} className="text-sm">{error}</li>
                    ))}
                  </ul>
                </div>
              </AlertDescription>
            </Alert>
          )}

          {/* Advertencias */}
          {validacion.advertencias && validacion.advertencias.length > 0 && (
            <Alert className="border-yellow-200 bg-yellow-50">
              <AlertCircle className="h-4 w-4 text-yellow-600" />
              <AlertDescription className="text-yellow-800">
                <div className="space-y-2">
                  <p className="font-medium">Advertencias:</p>
                  <ul className="list-disc list-inside space-y-1">
                    {validacion.advertencias.map((adv, i) => (
                      <li key={i} className="text-sm">{adv}</li>
                    ))}
                  </ul>
                </div>
              </AlertDescription>
            </Alert>
          )}
        </div>
      );
    }

    // Step 2: Formulario de datos adicionales
    if (currentStep === 'form') {
      return (
        <Form {...form}>
          <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
            {/* Plazos */}
            <div className="grid grid-cols-2 gap-4">
              <FormField
                control={form.control}
                name="datos_adicionales.plazo_dias"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Plazo (días) *</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        {...field}
                        onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="datos_adicionales.plazo_meses"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Plazo (meses)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        {...field}
                        onChange={(e) => field.onChange(parseInt(e.target.value) || undefined)}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            {/* Lugar de ejecución */}
            <FormField
              control={form.control}
              name="datos_adicionales.lugar_ejecucion"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Lugar de Ejecución *</FormLabel>
                  <FormControl>
                    <Input {...field} placeholder="Ej: Bogotá D.C." />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Descripción de la necesidad */}
            <FormField
              control={form.control}
              name="datos_adicionales.descripcion_necesidad"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Descripción de la Necesidad *</FormLabel>
                  <FormControl>
                    <Textarea
                      {...field}
                      rows={3}
                      placeholder="Describa la necesidad que justifica la contratación..."
                    />
                  </FormControl>
                  <FormDescription>
                    Mínimo 10 caracteres. Pre-poblado con el objeto del RP.
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Justificaciones (opcionales) */}
            <FormField
              control={form.control}
              name="datos_adicionales.justificacion_tecnica"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Justificación Técnica</FormLabel>
                  <FormControl>
                    <Textarea
                      {...field}
                      rows={2}
                      placeholder="Justificación técnica de la contratación..."
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="datos_adicionales.justificacion_legal"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Justificación Legal</FormLabel>
                  <FormControl>
                    <Textarea
                      {...field}
                      rows={2}
                      placeholder="Marco normativo aplicable..."
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Generar documentos */}
            <FormField
              control={form.control}
              name="generar_documentos"
              render={({ field }) => (
                <FormItem className="flex flex-row items-start space-x-3 space-y-0 rounded-md border p-4">
                  <FormControl>
                    <Checkbox
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                  <div className="space-y-1 leading-none">
                    <FormLabel>Generar documentos automáticamente</FormLabel>
                    <FormDescription>
                      Se generarán: Estudio Previo y Minuta de Contrato (BORRADOR)
                    </FormDescription>
                  </div>
                </FormItem>
              )}
            />

            {/* Footer buttons dentro del form */}
            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={handleClose}
                disabled={crearMutation.isPending}
              >
                Cancelar
              </Button>
              <Button type="submit" disabled={crearMutation.isPending}>
                {crearMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Crear Contrato
              </Button>
            </DialogFooter>
          </form>
        </Form>
      );
    }

    return null;
  };

  // =========================================================================
  // Render Principal
  // =========================================================================

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" />
            Crear Contrato desde RP
          </DialogTitle>
          <DialogDescription>
            {currentStep === 'validacion' && 'Verificando requisitos del Registro Presupuestal...'}
            {currentStep === 'form' && 'Complete los datos adicionales requeridos para el contrato'}
          </DialogDescription>
        </DialogHeader>

        {renderContent()}

        {/* Footer solo para step de validación */}
        {currentStep === 'validacion' && validacion && (
          <DialogFooter>
            <Button variant="outline" onClick={handleClose}>
              Cancelar
            </Button>
            <Button
              onClick={handleNext}
              disabled={!validacion.valido}
            >
              Continuar
            </Button>
          </DialogFooter>
        )}
      </DialogContent>
    </Dialog>
  );
}

export default CrearDesdeRPModal;
