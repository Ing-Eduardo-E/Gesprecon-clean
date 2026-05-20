/**
 * Modal para generar documentos contractuales
 * Permite seleccionar tipo de documento, completar datos y ver preview
 */

import { useState } from 'react';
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
import { getTodayISO } from '@/utils/dateUtils';
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { FechaHabilPicker } from '@/modules/configuracion';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, FileText, Eye, Download, FileDown } from 'lucide-react';
import {
  useGenerarDocumento,
  useDocumentoPreview,
  useExportarPDF,
  useExportarWord,
} from '../hooks/useDocumentos';
import type { GenerarDocumentoData, TipoDocumentoSIAType } from '../types/documento.types';
import { logger } from '@/utils/logger'
import {
  TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY,
  CategoriaDocumento,
} from '../types/documento.types';

// ============================================================================
// Schema de validación
// ============================================================================

const generarDocumentoSchema = z.object({
  tipo_documento: z.string().min(1, 'Seleccione un tipo de documento'),
  datos_adicionales: z.object({
    fecha_acta: z.string().optional(),
    hora_suscripcion: z.string().optional(),
    lugar_suscripcion: z.string().optional(),
    acuerdos_especiales: z.string().optional(),
    observaciones: z.string().optional(),
  }).optional(),
});

type FormData = z.infer<typeof generarDocumentoSchema>;

// ============================================================================
// Props
// ============================================================================

interface GenerarDocumentoModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  contratoId?: number;
  estudioPrevioId?: number;
  procesoContratacionId?: number;
  onDocumentoGenerado?: (documentoId: number) => void;
}

// ============================================================================
// Componente Principal
// ============================================================================

export function GenerarDocumentoModal({
  open,
  onOpenChange,
  contratoId,
  estudioPrevioId,
  procesoContratacionId,
  onDocumentoGenerado,
}: GenerarDocumentoModalProps) {
  const [documentoGeneradoId, setDocumentoGeneradoId] = useState<number | null>(null);
  const [currentTab, setCurrentTab] = useState<'form' | 'preview'>('form');

  // Hooks
  const generarMutation = useGenerarDocumento();
  const { data: previewHTML, isLoading: loadingPreview } = useDocumentoPreview(
    documentoGeneradoId || 0
  );
  const exportarPDFMutation = useExportarPDF();
  const exportarWordMutation = useExportarWord();

  // Form
  const form = useForm<FormData>({
    resolver: zodResolver(generarDocumentoSchema),
    defaultValues: {
      tipo_documento: '',
      datos_adicionales: {
        fecha_acta: getTodayISO(),
        hora_suscripcion: '',
        lugar_suscripcion: '',
        acuerdos_especiales: '',
        observaciones: '',
      },
    },
  });

  const tipoDocumentoSeleccionado = form.watch('tipo_documento');

  // =========================================================================
  // Handlers
  // =========================================================================

  const handleGenerar = async (data: FormData) => {
    try {
      const payload: GenerarDocumentoData = {
        tipo_documento: data.tipo_documento as TipoDocumentoSIAType,
        contrato_id: contratoId,
        estudio_previo_id: estudioPrevioId,
        proceso_contratacion_id: procesoContratacionId,
        datos_adicionales: data.datos_adicionales,
      };

      const resultado = await generarMutation.mutateAsync(payload);

      setDocumentoGeneradoId(resultado.data.id);
      setCurrentTab('preview');

      if (onDocumentoGenerado) {
        onDocumentoGenerado(resultado.data.id);
      }
    } catch (error) {
      logger.error('Error al generar documento:', error);
    }
  };

  const handleExportarPDF = async () => {
    if (!documentoGeneradoId) return;

    await exportarPDFMutation.mutateAsync({
      id: documentoGeneradoId,
      nombreArchivo: `documento-${documentoGeneradoId}.pdf`,
    });
  };

  const handleExportarWord = async () => {
    if (!documentoGeneradoId) return;

    await exportarWordMutation.mutateAsync({
      id: documentoGeneradoId,
      nombreArchivo: `documento-${documentoGeneradoId}.docx`,
    });
  };

  const handleClose = () => {
    if (!generarMutation.isPending) {
      onOpenChange(false);
      setDocumentoGeneradoId(null);
      setCurrentTab('form');
      form.reset();
    }
  };

  // =========================================================================
  // Helpers
  // =========================================================================

  const requiereDatosAdicionales = (tipo: string): boolean => {
    // Actas requieren datos adicionales
    const tiposConDatos = [
      'ACTA_INICIO',
      'ACTA_SUSPENSION',
      'ACTA_REINICIO',
      'ACTA_RECEPCION',
      'ACTA_LIQUIDACION',
    ];
    return tiposConDatos.includes(tipo);
  };

  // =========================================================================
  // Render
  // =========================================================================

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" />
            Generar Documento Contractual
          </DialogTitle>
          <DialogDescription>
            Seleccione el tipo de documento y complete los datos requeridos
          </DialogDescription>
        </DialogHeader>

        <Tabs value={currentTab} onValueChange={(v) => setCurrentTab(v as 'form' | 'preview')} className="flex-1 flex flex-col overflow-hidden">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="form" disabled={generarMutation.isPending}>
              <FileText className="h-4 w-4 mr-2" />
              Formulario
            </TabsTrigger>
            <TabsTrigger value="preview" disabled={!documentoGeneradoId}>
              <Eye className="h-4 w-4 mr-2" />
              Vista Previa
            </TabsTrigger>
          </TabsList>

          {/* Tab: Formulario */}
          <TabsContent value="form" className="flex-1 overflow-y-auto mt-4">
            <Form {...form}>
              <form onSubmit={form.handleSubmit(handleGenerar)} className="space-y-4">
                {/* Selector de tipo de documento */}
                <FormField
                  control={form.control}
                  name="tipo_documento"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Tipo de Documento *</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccione el tipo de documento" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {/* Estudios */}
                          <SelectGroup>
                            <SelectLabel>Estudios Previos</SelectLabel>
                            {TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY[CategoriaDocumento.ESTUDIOS].map((opt) => (
                              <SelectItem key={opt.value} value={opt.value}>
                                {opt.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>

                          {/* Contratos */}
                          <SelectGroup>
                            <SelectLabel>Contratos</SelectLabel>
                            {TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY[CategoriaDocumento.CONTRATOS].map((opt) => (
                              <SelectItem key={opt.value} value={opt.value}>
                                {opt.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>

                          {/* Actas */}
                          <SelectGroup>
                            <SelectLabel>Actas</SelectLabel>
                            {TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY[CategoriaDocumento.ACTAS].map((opt) => (
                              <SelectItem key={opt.value} value={opt.value}>
                                {opt.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>

                          {/* Modificaciones */}
                          <SelectGroup>
                            <SelectLabel>Modificaciones</SelectLabel>
                            {TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY[CategoriaDocumento.MODIFICACIONES].map((opt) => (
                              <SelectItem key={opt.value} value={opt.value}>
                                {opt.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>

                          {/* Certificaciones */}
                          <SelectGroup>
                            <SelectLabel>Certificaciones</SelectLabel>
                            {TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY[CategoriaDocumento.CERTIFICACIONES].map((opt) => (
                              <SelectItem key={opt.value} value={opt.value}>
                                {opt.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                      <FormDescription>
                        El documento se generará automáticamente con los datos del contrato
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Datos adicionales (solo para ciertos tipos) */}
                {tipoDocumentoSeleccionado && requiereDatosAdicionales(tipoDocumentoSeleccionado) && (
                  <div className="border rounded-lg p-4 space-y-4 bg-muted/50">
                    <h4 className="font-medium text-sm">Datos Adicionales</h4>

                    <div className="grid grid-cols-2 gap-4">
                      <FormField
                        control={form.control}
                        name="datos_adicionales.fecha_acta"
                        render={({ field }) => (
                          <FormItem>
                            <FormControl>
                              <FechaHabilPicker
                                value={field.value || ''}
                                onChange={field.onChange}
                                label="Fecha del Acta"
                                soloHabiles={true}
                                error={form.formState.errors.datos_adicionales?.fecha_acta?.message}
                              />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name="datos_adicionales.hora_suscripcion"
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Hora de Suscripción</FormLabel>
                            <FormControl>
                              <Input type="time" {...field} />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />
                    </div>

                    <FormField
                      control={form.control}
                      name="datos_adicionales.lugar_suscripcion"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Lugar de Suscripción</FormLabel>
                          <FormControl>
                            <Input {...field} placeholder="Ej: Bogotá D.C." />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="datos_adicionales.acuerdos_especiales"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Acuerdos Especiales</FormLabel>
                          <FormControl>
                            <Textarea {...field} rows={3} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="datos_adicionales.observaciones"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Observaciones</FormLabel>
                          <FormControl>
                            <Textarea {...field} rows={2} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                )}

                {/* Info sobre generación automática */}
                {tipoDocumentoSeleccionado && !requiereDatosAdicionales(tipoDocumentoSeleccionado) && (
                  <Alert>
                    <AlertDescription>
                      Este documento se generará automáticamente con los datos disponibles del contrato,
                      beneficiario y registro presupuestal. No requiere datos adicionales.
                    </AlertDescription>
                  </Alert>
                )}

                {/* Botones del formulario */}
                <DialogFooter>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleClose}
                    disabled={generarMutation.isPending}
                  >
                    Cancelar
                  </Button>
                  <Button type="submit" disabled={generarMutation.isPending || !tipoDocumentoSeleccionado}>
                    {generarMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                    Generar Documento
                  </Button>
                </DialogFooter>
              </form>
            </Form>
          </TabsContent>

          {/* Tab: Vista Previa */}
          <TabsContent value="preview" className="flex-1 overflow-hidden mt-4">
            <div className="h-full flex flex-col">
              {/* Barra de acciones */}
              <div className="flex gap-2 mb-4">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleExportarPDF}
                  disabled={exportarPDFMutation.isPending}
                >
                  {exportarPDFMutation.isPending ? (
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <Download className="h-4 w-4 mr-2" />
                  )}
                  Descargar PDF
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleExportarWord}
                  disabled={exportarWordMutation.isPending}
                >
                  {exportarWordMutation.isPending ? (
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <FileDown className="h-4 w-4 mr-2" />
                  )}
                  Descargar Word
                </Button>
              </div>

              {/* Preview iframe */}
              <div className="flex-1 border rounded-lg overflow-hidden bg-white">
                {loadingPreview ? (
                  <div className="flex items-center justify-center h-full">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                  </div>
                ) : previewHTML ? (
                  <iframe
                    srcDoc={previewHTML}
                    className="w-full h-full"
                    title="Vista previa del documento"
                    sandbox="allow-same-origin"
                  />
                ) : (
                  <div className="flex items-center justify-center h-full text-muted-foreground">
                    No hay vista previa disponible
                  </div>
                )}
              </div>
            </div>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
}
