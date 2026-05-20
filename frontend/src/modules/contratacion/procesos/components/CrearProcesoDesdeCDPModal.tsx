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
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Checkbox } from '@/components/ui/checkbox';
import { Loader2, FileText, AlertCircle, CheckCircle2 } from 'lucide-react';
import { logger } from '@/utils/logger'
import {
    useCdpsDisponibles,
    useValidarCDP,
    useCrearProcesoDesdeCDP,
} from '../../hooks/useProcesos';
import {
    ModalidadContratacion,
    TipoContrato
} from '../../types/proceso.types';

// ============================================================================
// Constants
// ============================================================================

const MODALIDADES: { value: ModalidadContratacion; label: string }[] = [
    { value: 'CONTRATACION_DIRECTA', label: 'Contratación Directa' },
    { value: 'MINIMA_CUANTIA', label: 'Mínima Cuantía' },
    { value: 'SELECCION_ABREVIADA_MENOR_CUANTIA', label: 'Selección Abreviada Menor Cuantía' },
    { value: 'CONCURSO_MERITOS', label: 'Concurso de Méritos' },
    { value: 'LICITACION_PUBLICA', label: 'Licitación Pública' },
];

const TIPOS_CONTRATO: { value: TipoContrato; label: string }[] = [
    { value: 'PRESTACION_SERVICIOS', label: 'Prestación de Servicios' },
    { value: 'SUMINISTRO', label: 'Suministro' },
    { value: 'COMPRAVENTA', label: 'Compraventa' },
    { value: 'OBRA', label: 'Obra' },
    { value: 'CONSULTORIA', label: 'Consultoría' },
    { value: 'ARRENDAMIENTO', label: 'Arrendamiento' },
    { value: 'INTERVENTORIA', label: 'Interventoría' },
    { value: 'INTERADMINISTRATIVO', label: 'Interadministrativo' },
];

// ============================================================================
// Schema de validación
// ============================================================================

const crearProcesoSchema = z.object({
    cdp_id: z.number().int().positive(),
    datos_proceso: z.object({
        tipo_contratacion: z.string().min(1, 'Requerido'),
        modalidad_seleccion: z.string().min(1, 'Requerido'),
        objeto_contrato: z.string().min(10, 'Mínimo 10 caracteres'),
    }),
    datos_estudio: z.object({
        justificacion: z.string().min(10, 'Mínimo 10 caracteres'),
        especificaciones_tecnicas: z.string().optional(),
        criterios_evaluacion: z.string().optional(),
    }),
    generar_documentos: z.boolean(),
});

type FormData = z.infer<typeof crearProcesoSchema>;

// ============================================================================
// Props del componente
// ============================================================================

interface CrearProcesoDesdeCDPModalProps {
    open: boolean;
    onOpenChange: (open: boolean) => void;
}

// ============================================================================
// Componente Principal
// ============================================================================

export function CrearProcesoDesdeCDPModal({
    open,
    onOpenChange,
}: CrearProcesoDesdeCDPModalProps) {
    const [currentStep, setCurrentStep] = useState<'seleccion' | 'validacion' | 'form'>('seleccion');
    const [selectedCdpId, setSelectedCdpId] = useState<number | null>(null);

    // Hooks
    const { data: cdps, isLoading: cargandoCdps } = useCdpsDisponibles();
    const { data: validacion, isLoading: validando, isFetching: refetchingValidacion } = useValidarCDP(selectedCdpId || 0);
    const crearMutation = useCrearProcesoDesdeCDP();

    // Form
    const form = useForm<FormData>({
        resolver: zodResolver(crearProcesoSchema),
        defaultValues: {
            datos_proceso: {
                tipo_contratacion: 'PRESTACION_SERVICIOS',
                modalidad_seleccion: 'CONTRATACION_DIRECTA',
                objeto_contrato: '',
            },
            datos_estudio: {
                justificacion: '',
                especificaciones_tecnicas: '',
                criterios_evaluacion: '',
            },
            generar_documentos: true,
        },
    });

    // =========================================================================
    // Handlers
    // =========================================================================

    const handleSubmit = async (data: FormData) => {
        try {
            await crearMutation.mutateAsync(data);

            onOpenChange(false);
            // Opcional: navegar al proceso creado navegando por ID:
            // navigate(`/contratacion/procesos/${resultado.data.proceso.id}`);
            setCurrentStep('seleccion');
            setSelectedCdpId(null);
            form.reset();
        } catch (error) {
            logger.error('Error al crear proceso:', error);
        }
    };

    const handleCdpSelect = (cdpIdStr: string) => {
        const cdpId = parseInt(cdpIdStr, 10);
        setSelectedCdpId(cdpId);
        form.setValue('cdp_id', cdpId);
        setCurrentStep('validacion');
    };

    const handleNextToForm = () => {
        if (validacion?.valido && validacion.cdp) {
            // Auto-poblar datos por defecto si aplican
            form.setValue('datos_proceso.objeto_contrato', validacion.cdp.objeto_gasto);
            setCurrentStep('form');
        }
    };

    const handleClose = () => {
        if (!crearMutation.isPending) {
            onOpenChange(false);
            setCurrentStep('seleccion');
            setSelectedCdpId(null);
            form.reset();
        }
    };

    // =========================================================================
    // Renderizado condicional según step
    // =========================================================================

    const renderContent = () => {
        // Step 1: Selección de CDP
        if (currentStep === 'seleccion') {
            if (cargandoCdps) {
                return (
                    <div className="flex flex-col items-center justify-center py-8 space-y-4">
                        <Loader2 className="h-8 w-8 animate-spin text-primary" />
                        <p className="text-sm text-muted-foreground">Cargando CDPs disponibles...</p>
                    </div>
                );
            }

            if (!cdps || cdps.length === 0) {
                return (
                    <Alert>
                        <AlertCircle className="h-4 w-4" />
                        <AlertDescription>
                            No hay CDPs disponibles (certificados y sin proceso asociado) para su empresa.
                        </AlertDescription>
                    </Alert>
                );
            }

            return (
                <div className="space-y-4 py-4">
                    <p className="text-sm text-muted-foreground mb-4">
                        Seleccione el Certificado de Disponibilidad Presupuestal (CDP) base para el nuevo proceso.
                    </p>
                    <div className="space-y-2 max-h-[50vh] overflow-y-auto">
                        {cdps.map((cdp) => (
                            <div
                                key={cdp.id}
                                className="border p-4 rounded-lg flex justify-between items-center hover:bg-muted/50 transition-colors cursor-pointer"
                                onClick={() => handleCdpSelect(cdp.id.toString())}
                            >
                                <div>
                                    <h4 className="font-medium text-sm">CDP #{cdp.numero_cdp}</h4>
                                    <p className="text-xs text-muted-foreground mt-1 line-clamp-1" title={cdp.objeto_gasto}>
                                        {cdp.objeto_gasto}
                                    </p>
                                </div>
                                <div className="text-right">
                                    <p className="font-medium text-sm tabular-nums">
                                        ${Number(cdp.disponible).toLocaleString()}
                                    </p>
                                    <Button variant="ghost" size="sm" className="mt-1">
                                        Seleccionar
                                    </Button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            );
        }

        // Step 2: Validación automática del CDP
        if (currentStep === 'validacion') {
            if (validando || refetchingValidacion) {
                return (
                    <div className="flex flex-col items-center justify-center py-8 space-y-4">
                        <Loader2 className="h-8 w-8 animate-spin text-primary" />
                        <p className="text-sm text-muted-foreground">Validando requisitos del CDP...</p>
                    </div>
                );
            }

            if (!validacion) {
                return (
                    <Alert variant="destructive">
                        <AlertCircle className="h-4 w-4" />
                        <AlertDescription>
                            No se pudo validar el Certificado de Disponibilidad Presupuestal.
                        </AlertDescription>
                    </Alert>
                );
            }

            return (
                <div className="space-y-4 py-4">
                    <div className="rounded-lg border p-4 space-y-2">
                        <h4 className="font-medium">CDP Seleccionado</h4>
                        <div className="grid grid-cols-2 gap-2 text-sm">
                            <div>
                                <span className="text-muted-foreground">Número:</span>
                                <p className="font-medium">{validacion.cdp?.numero_cdp}</p>
                            </div>
                            <div>
                                <span className="text-muted-foreground">Disponible:</span>
                                <p className="font-medium tabular-nums">
                                    ${Number(validacion.cdp?.disponible || 0).toLocaleString()}
                                </p>
                            </div>
                            <div className="col-span-2">
                                <span className="text-muted-foreground">Objeto del Gasto:</span>
                                <p className="text-sm mt-1">{validacion.cdp?.objeto_gasto}</p>
                            </div>
                        </div>
                    </div>

                    {validacion.valido ? (
                        <Alert className="border-green-200 bg-green-50">
                            <CheckCircle2 className="h-4 w-4 text-green-600" />
                            <AlertDescription className="text-green-800">
                                El CDP cumple con todos los requisitos para iniciar un proceso precontractual.
                            </AlertDescription>
                        </Alert>
                    ) : (
                        <Alert variant="destructive">
                            <AlertCircle className="h-4 w-4" />
                            <AlertDescription>
                                <div className="space-y-2">
                                    <p className="font-medium">El CDP no puede ser usado para crear un proceso:</p>
                                    <ul className="list-disc list-inside space-y-1">
                                        {validacion.errores?.map((error, i) => (
                                            <li key={i} className="text-sm">{error}</li>
                                        ))}
                                    </ul>
                                </div>
                            </AlertDescription>
                        </Alert>
                    )}
                </div>
            );
        }

        // Step 3: Formulario de datos de proceso y estudio previo
        if (currentStep === 'form') {
            return (
                <Form {...form}>
                    <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4 py-4">
                        <div className="grid grid-cols-2 gap-4">
                            <FormField
                                control={form.control}
                                name="datos_proceso.tipo_contratacion"
                                render={({ field }) => (
                                    <FormItem>
                                        <FormLabel>Tipo de Contrato *</FormLabel>
                                        <Select onValueChange={field.onChange} defaultValue={field.value}>
                                            <FormControl>
                                                <SelectTrigger>
                                                    <SelectValue placeholder="Seleccione..." />
                                                </SelectTrigger>
                                            </FormControl>
                                            <SelectContent>
                                                {TIPOS_CONTRATO.map((tipo) => (
                                                    <SelectItem key={tipo.value} value={tipo.value}>
                                                        {tipo.label}
                                                    </SelectItem>
                                                ))}
                                            </SelectContent>
                                        </Select>
                                        <FormMessage />
                                    </FormItem>
                                )}
                            />

                            <FormField
                                control={form.control}
                                name="datos_proceso.modalidad_seleccion"
                                render={({ field }) => (
                                    <FormItem>
                                        <FormLabel>Modalidad Selección *</FormLabel>
                                        <Select onValueChange={field.onChange} defaultValue={field.value}>
                                            <FormControl>
                                                <SelectTrigger>
                                                    <SelectValue placeholder="Seleccione..." />
                                                </SelectTrigger>
                                            </FormControl>
                                            <SelectContent>
                                                {MODALIDADES.map((mod) => (
                                                    <SelectItem key={mod.value} value={mod.value}>
                                                        {mod.label}
                                                    </SelectItem>
                                                ))}
                                            </SelectContent>
                                        </Select>
                                        <FormMessage />
                                    </FormItem>
                                )}
                            />
                        </div>

                        <FormField
                            control={form.control}
                            name="datos_proceso.objeto_contrato"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>Objeto del Contrato *</FormLabel>
                                    <FormControl>
                                        <Textarea
                                            {...field}
                                            rows={2}
                                            placeholder="Objeto principal del proceso..."
                                        />
                                    </FormControl>
                                    <FormDescription>
                                        Inicializado con el objeto del CDP. Ajuste si es necesario.
                                    </FormDescription>
                                    <FormMessage />
                                </FormItem>
                            )}
                        />

                        <FormField
                            control={form.control}
                            name="datos_estudio.justificacion"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>Justificación de la necesidad *</FormLabel>
                                    <FormControl>
                                        <Textarea
                                            {...field}
                                            rows={3}
                                            placeholder="Justificación del estudio previo..."
                                        />
                                    </FormControl>
                                    <FormMessage />
                                </FormItem>
                            )}
                        />

                        <FormField
                            control={form.control}
                            name="generar_documentos"
                            render={({ field }) => (
                                <FormItem className="flex flex-row items-start space-x-3 space-y-0 rounded-md border p-4 bg-muted/20">
                                    <FormControl>
                                        <Checkbox
                                            checked={field.value}
                                            onCheckedChange={field.onChange}
                                        />
                                    </FormControl>
                                    <div className="space-y-1 leading-none">
                                        <FormLabel>Generar Documentos Iniciales</FormLabel>
                                        <FormDescription>
                                            Se creará el documento pre-configurado de Estudio Previo y Solicitud de Contratación.
                                        </FormDescription>
                                    </div>
                                </FormItem>
                            )}
                        />

                        <DialogFooter className="pt-4">
                            <Button
                                type="button"
                                variant="ghost"
                                onClick={() => setCurrentStep('seleccion')}
                                disabled={crearMutation.isPending}
                            >
                                Volver
                            </Button>
                            <Button type="submit" disabled={crearMutation.isPending}>
                                {crearMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                                Crear Proceso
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
                        Crear Proceso desde CDP
                    </DialogTitle>
                    <DialogDescription>
                        {currentStep === 'seleccion' && 'Paso 1: Seleccione un CDP disponible base del proceso.'}
                        {currentStep === 'validacion' && 'Paso 2: Verificando compatibilidad pre-contractual del CDP.'}
                        {currentStep === 'form' && 'Paso 3: Defina modalidad, tipo y los datos iniciales de estudios previos.'}
                    </DialogDescription>
                </DialogHeader>

                {renderContent()}

                {/* Footer para pasos intermedios (seleccion y validacion) */}
                {currentStep === 'seleccion' && (
                    <DialogFooter>
                        {/* No buttons for this step apart from general close on X */}
                        <Button variant="outline" onClick={handleClose}>Cancelar</Button>
                    </DialogFooter>
                )}

                {currentStep === 'validacion' && (
                    <DialogFooter>
                        <Button variant="ghost" onClick={() => setCurrentStep('seleccion')}>
                            Cambiar CDP
                        </Button>
                        <Button
                            onClick={handleNextToForm}
                            disabled={!validacion?.valido}
                        >
                            Continuar a Formulario
                        </Button>
                    </DialogFooter>
                )}
            </DialogContent>
        </Dialog>
    );
}

export default CrearProcesoDesdeCDPModal;
