/**
 * Modal para importación de OPs desde Excel
 * Incluye descarga de plantilla y carga de archivo
 */
import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { obligacionesKeys } from '../../../hooks/useObligaciones';
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import {
    Download,
    Upload,
    FileSpreadsheet,
    CheckCircle2,
    AlertCircle,
    AlertTriangle,
    Info,
    HelpCircle,
    Table,
    FileText,
    List
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '@/lib/theme';
import api from '@/services/api';

interface ImportarOPsModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSuccess?: () => void;
    vigenciaFiscal?: number;
}

interface ResultadoImportacion {
    importados: number;
    errores: { fila: number; error: string }[];
    advertencias: { fila: number; advertencia: string }[];
    total_procesados: number;
    ops_creadas: { fila: number; numero_op: string; rp: string; valor: number; estado: string; cuota_vinculada?: number }[];
    modo_historico: boolean;
}

export function ImportarOPsModal({ isOpen, onClose, onSuccess, vigenciaFiscal }: ImportarOPsModalProps) {
    const queryClient = useQueryClient();
    const [archivo, setArchivo] = useState<File | null>(null);
    const [modoHistorico, setModoHistorico] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [isDownloading, setIsDownloading] = useState(false);
    const [resultado, setResultado] = useState<ResultadoImportacion | null>(null);
    const [mostrarInstrucciones, setMostrarInstrucciones] = useState(true);

    const vigencia = vigenciaFiscal || 0; // Sin fallback a fecha del sistema

    const handleDescargarPlantilla = async () => {
        setIsDownloading(true);
        try {
            const response = await api.get(
                `/presupuestal/obligaciones-presupuestales/descargar_plantilla/?vigencia_fiscal=${vigencia}`,
                { responseType: 'blob' }
            );

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `plantilla_ops_${vigencia}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);

            toast.success('Plantilla descargada', {
                description: 'Revise las hojas de RPs y Cuotas disponibles'
            });
        } catch (error: unknown) {
            toast.error('Error al descargar plantilla', {
                description: error.message
            });
        } finally {
            setIsDownloading(false);
        }
    };

    const handleSeleccionarArchivo = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
                toast.error('Archivo inválido', { description: 'Solo se permiten archivos Excel (.xlsx o .xls)' });
                return;
            }
            setArchivo(file);
            setResultado(null);
        }
    };

    const handleImportar = async () => {
        if (!archivo) {
            toast.error('Seleccione un archivo');
            return;
        }

        setIsLoading(true);
        try {
            const formData = new FormData();
            formData.append('file', archivo);
            formData.append('vigencia_fiscal', vigencia.toString());
            formData.append('modo_historico', modoHistorico.toString());

            const response = await api.post(
                '/presupuestal/obligaciones-presupuestales/importar_excel/',
                formData,
                { headers: { 'Content-Type': 'multipart/form-data' } }
            );

            setResultado(response.data);

            if (response.data.importados > 0) {
                // Invalidar todas las queries relacionadas con OPs
                queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
                queryClient.invalidateQueries({ queryKey: obligacionesKeys.estadisticas() });
                queryClient.invalidateQueries({ queryKey: obligacionesKeys.dashboard() });
                queryClient.invalidateQueries({ queryKey: obligacionesKeys.cuotasListas() });

                toast.success(`${response.data.importados} OPs importadas correctamente`);
                onSuccess?.();
            } else if (response.data.errores.length > 0) {
                toast.error('No se importaron OPs', { description: 'Revise los errores' });
            }
        } catch (error: unknown) {
            toast.error('Error al importar', {
                description: error.response?.data?.error || error.message
            });
        } finally {
            setIsLoading(false);
        }
    };

    const handleCerrar = () => {
        setArchivo(null);
        setResultado(null);
        setModoHistorico(false);
        onClose();
    };

    return (
        <Dialog open={isOpen} onOpenChange={(open) => !open && handleCerrar()}>
            <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2 text-xl">
                        <FileSpreadsheet className="h-6 w-6 text-emerald-600" />
                        Importar Obligaciones Presupuestales
                    </DialogTitle>
                    <DialogDescription>
                        Importar OPs desde archivo Excel para migración de datos históricos
                    </DialogDescription>
                </DialogHeader>

                <div className="space-y-6">
                    {/* Instrucciones colapsables */}
                    <Card className={cn(
                        "border-blue-200 dark:border-blue-800 bg-gradient-to-br from-blue-50 dark:from-blue-950/30 to-slate-50 dark:to-pres-bg-inset",
                        "transition-all duration-300"
                    )}>
                        <CardContent className="p-4">
                            <button
                                onClick={() => setMostrarInstrucciones(!mostrarInstrucciones)}
                                className="flex items-center justify-between w-full"
                            >
                                <div className="flex items-center gap-2">
                                    <HelpCircle className="h-5 w-5 text-blue-600" />
                                    <span className="font-semibold text-blue-900 dark:text-blue-200">
                                        Instrucciones de la Plantilla
                                    </span>
                                </div>
                                <Badge variant="secondary" className="bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300">
                                    {mostrarInstrucciones ? 'Ocultar' : 'Mostrar'}
                                </Badge>
                            </button>

                            {mostrarInstrucciones && (
                                <div className="mt-4 space-y-4">
                                    {/* Descripción de hojas */}
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                        <div className="flex items-start gap-3 p-3 bg-pres-bg-card rounded-lg border border-pres-border">
                                            <Table className="h-5 w-5 text-indigo-600 dark:text-indigo-400 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">Hoja: RPs_Disponibles</div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    Lista de RPs expedidos. Copie el <code className="bg-pres-bg-inset px-1 rounded">rp_numero</code> de aquí.
                                                </div>
                                            </div>
                                        </div>

                                        <div className="flex items-start gap-3 p-3 bg-pres-bg-card rounded-lg border border-pres-border">
                                            <List className="h-5 w-5 text-purple-600 dark:text-purple-400 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">Hoja: Cuotas_Programadas</div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    Cuotas de cronograma. Copie el <code className="bg-pres-bg-inset px-1 rounded">cuota_id</code> si desea vincular.
                                                </div>
                                            </div>
                                        </div>

                                        <div className="flex items-start gap-3 p-3 bg-pres-bg-card rounded-lg border border-pres-border">
                                            <FileText className="h-5 w-5 text-emerald-600 dark:text-emerald-400 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">Hoja: Importar_OPs</div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    <span className="text-emerald-700 dark:text-emerald-400 font-medium">Esta es la hoja a diligenciar</span> con las OPs a importar.
                                                </div>
                                            </div>
                                        </div>

                                        <div className="flex items-start gap-3 p-3 bg-pres-bg-card rounded-lg border border-pres-border">
                                            <Info className="h-5 w-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">Hoja: Instrucciones</div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    Guía detallada de uso con todos los campos y validaciones.
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Campos */}
                                    <div className="space-y-3">
                                        <h4 className="font-semibold text-pres-text flex items-center gap-2">
                                            <span className="w-3 h-3 bg-blue-600 rounded-full"></span>
                                            Campos Obligatorios (Azul)
                                        </h4>
                                        <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-sm">
                                            <div className="p-2 bg-blue-50 dark:bg-blue-950/30 rounded border border-blue-200 dark:border-blue-800">
                                                <code className="font-semibold text-blue-800 dark:text-blue-300">rp_numero</code>
                                                <div className="text-xs text-blue-700 dark:text-blue-400 mt-1">Ej: RP-2026-0001</div>
                                            </div>
                                            <div className="p-2 bg-blue-50 dark:bg-blue-950/30 rounded border border-blue-200 dark:border-blue-800">
                                                <code className="font-semibold text-blue-800 dark:text-blue-300">objeto_obligacion</code>
                                                <div className="text-xs text-blue-700 dark:text-blue-400 mt-1">Descripción de la OP</div>
                                            </div>
                                            <div className="p-2 bg-blue-50 dark:bg-blue-950/30 rounded border border-blue-200 dark:border-blue-800">
                                                <code className="font-semibold text-blue-800 dark:text-blue-300">valor_total</code>
                                                <div className="text-xs text-blue-700 dark:text-blue-400 mt-1">Sin separadores (5000000)</div>
                                            </div>
                                        </div>

                                        <h4 className="font-semibold text-pres-text flex items-center gap-2 mt-4">
                                            <span className="w-3 h-3 bg-emerald-600 rounded-full"></span>
                                            Campos Opcionales (Verde)
                                        </h4>
                                        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
                                            <div className="p-2 bg-emerald-50 dark:bg-emerald-950/30 rounded border border-emerald-200 dark:border-emerald-800">
                                                <code className="font-medium text-emerald-800 dark:text-emerald-300">cuota_id</code>
                                                <div className="text-xs text-emerald-700 dark:text-emerald-400">Vincular a cuota</div>
                                            </div>
                                            <div className="p-2 bg-emerald-50 dark:bg-emerald-950/30 rounded border border-emerald-200 dark:border-emerald-800">
                                                <code className="font-medium text-emerald-800 dark:text-emerald-300">documento_tipo</code>
                                                <div className="text-xs text-emerald-700 dark:text-emerald-400">FACTURA, NOMINA...</div>
                                            </div>
                                            <div className="p-2 bg-emerald-50 dark:bg-emerald-950/30 rounded border border-emerald-200 dark:border-emerald-800">
                                                <code className="font-medium text-emerald-800 dark:text-emerald-300">estado</code>
                                                <div className="text-xs text-emerald-700 dark:text-emerald-400">ELABORADA, CAUSADA, PAGADA</div>
                                            </div>
                                            <div className="p-2 bg-emerald-50 dark:bg-emerald-950/30 rounded border border-emerald-200 dark:border-emerald-800">
                                                <code className="font-medium text-emerald-800 dark:text-emerald-300">fecha_causacion</code>
                                                <div className="text-xs text-emerald-700 dark:text-emerald-400">YYYY-MM-DD</div>
                                            </div>
                                        </div>
                                    </div>

                                    <Alert className="bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800">
                                        <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                                        <AlertDescription className="text-amber-800 dark:text-amber-300 text-sm">
                                            <strong>Modo Histórico:</strong> Active esta opción para importar OPs con estados finales
                                            (CAUSADA, PAGADA) directamente. Útil para migración desde sistemas anteriores.
                                        </AlertDescription>
                                    </Alert>
                                </div>
                            )}
                        </CardContent>
                    </Card>

                    {/* Acciones */}
                    <div className="flex flex-col md:flex-row gap-4">
                        {/* Descargar plantilla */}
                        <Card className="flex-1 border-pres-border hover:border-emerald-300 dark:hover:border-emerald-600 transition-colors">
                            <CardContent className="p-4">
                                <div className="flex items-center gap-3 mb-3">
                                    <div className="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center">
                                        <Download className="h-5 w-5 text-emerald-600" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-pres-text">Paso 1: Descargar Plantilla</h3>
                                        <p className="text-xs text-pres-text-secondary">Incluye RPs y cuotas disponibles</p>
                                    </div>
                                </div>
                                <Button
                                    onClick={handleDescargarPlantilla}
                                    disabled={isDownloading}
                                    className="w-full gap-2 bg-emerald-600 hover:bg-emerald-700"
                                >
                                    {isDownloading ? (
                                        <>
                                            <div className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full" />
                                            Descargando...
                                        </>
                                    ) : (
                                        <>
                                            <FileSpreadsheet className="h-4 w-4" />
                                            Descargar plantilla_{vigencia}.xlsx
                                        </>
                                    )}
                                </Button>
                            </CardContent>
                        </Card>

                        {/* Cargar archivo */}
                        <Card className="flex-1 border-pres-border hover:border-blue-300 dark:hover:border-blue-600 transition-colors">
                            <CardContent className="p-4">
                                <div className="flex items-center gap-3 mb-3">
                                    <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center">
                                        <Upload className="h-5 w-5 text-blue-600" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-pres-text">Paso 2: Cargar Archivo</h3>
                                        <p className="text-xs text-pres-text-secondary">Archivo Excel diligenciado</p>
                                    </div>
                                </div>
                                <label className="cursor-pointer">
                                    <input
                                        type="file"
                                        accept=".xlsx,.xls"
                                        onChange={handleSeleccionarArchivo}
                                        className="hidden"
                                    />
                                    <div className={cn(
                                        "w-full py-2 px-4 rounded-md text-center transition-colors",
                                        "border-2 border-dashed",
                                        archivo
                                            ? "border-blue-400 dark:border-blue-600 bg-blue-50 dark:bg-blue-950/30 text-blue-700 dark:text-blue-300"
                                            : "border-pres-border hover:border-blue-400 dark:hover:border-blue-600 text-pres-text-secondary"
                                    )}>
                                        {archivo ? (
                                            <span className="flex items-center justify-center gap-2">
                                                <FileSpreadsheet className="h-4 w-4" />
                                                {archivo.name}
                                            </span>
                                        ) : (
                                            "Seleccionar archivo Excel"
                                        )}
                                    </div>
                                </label>
                            </CardContent>
                        </Card>
                    </div>

                    {/* Modo histórico */}
                    <div className="flex items-center justify-between p-4 bg-pres-bg-inset rounded-lg border border-pres-border transition-colors">
                        <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center">
                                <AlertTriangle className="h-4 w-4 text-orange-600" />
                            </div>
                            <div>
                                <Label htmlFor="modo-historico" className="font-medium text-pres-text">
                                    Modo Histórico (Migración)
                                </Label>
                                <p className="text-xs text-pres-text-secondary">
                                    Permite crear OPs directamente en estado CAUSADA o PAGADA
                                </p>
                            </div>
                        </div>
                        <Switch
                            id="modo-historico"
                            checked={modoHistorico}
                            onCheckedChange={setModoHistorico}
                        />
                    </div>

                    {/* Botón importar */}
                    {archivo && (
                        <Button
                            onClick={handleImportar}
                            disabled={isLoading}
                            className="w-full gap-2 h-12 text-lg"
                        >
                            {isLoading ? (
                                <>
                                    <div className="animate-spin h-5 w-5 border-2 border-white border-t-transparent rounded-full" />
                                    Importando...
                                </>
                            ) : (
                                <>
                                    <Upload className="h-5 w-5" />
                                    Importar OPs
                                </>
                            )}
                        </Button>
                    )}

                    {/* Resultados */}
                    {resultado && (
                        <div className="space-y-4">
                            <h3 className="font-semibold text-lg flex items-center gap-2">
                                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                                Resultado de la Importación
                            </h3>

                            <div className="grid grid-cols-3 gap-4">
                                <Card className="border-emerald-200 dark:border-emerald-800 bg-emerald-50 dark:bg-emerald-950/30 transition-colors">
                                    <CardContent className="p-4 text-center">
                                        <div className="text-2xl font-bold text-emerald-700 dark:text-emerald-400">{resultado.importados}</div>
                                        <div className="text-sm text-emerald-600 dark:text-emerald-400">Importadas</div>
                                    </CardContent>
                                </Card>
                                <Card className="border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 transition-colors">
                                    <CardContent className="p-4 text-center">
                                        <div className="text-2xl font-bold text-amber-700 dark:text-amber-400">{resultado.advertencias.length}</div>
                                        <div className="text-sm text-amber-600 dark:text-amber-400">Advertencias</div>
                                    </CardContent>
                                </Card>
                                <Card className="border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-950/30 transition-colors">
                                    <CardContent className="p-4 text-center">
                                        <div className="text-2xl font-bold text-red-700 dark:text-red-400">{resultado.errores.length}</div>
                                        <div className="text-sm text-red-600 dark:text-red-400">Errores</div>
                                    </CardContent>
                                </Card>
                            </div>

                            {/* OPs creadas */}
                            {resultado.ops_creadas.length > 0 && (
                                <Card className="border-emerald-200 dark:border-emerald-800">
                                    <CardContent className="p-4">
                                        <h4 className="font-medium text-emerald-800 dark:text-emerald-300 mb-2">OPs Creadas:</h4>
                                        <div className="max-h-40 overflow-y-auto space-y-1">
                                            {resultado.ops_creadas.map((op, idx) => (
                                                <div key={idx} className="flex items-center justify-between text-sm p-2 bg-emerald-50 dark:bg-emerald-950/30 rounded">
                                                    <span className="font-medium">{op.numero_op}</span>
                                                    <span className="text-pres-text-secondary">{op.rp}</span>
                                                    <span className="font-medium text-emerald-700 dark:text-emerald-400">${op.valor.toLocaleString()}</span>
                                                    <Badge variant="secondary">{op.estado}</Badge>
                                                </div>
                                            ))}
                                        </div>
                                    </CardContent>
                                </Card>
                            )}

                            {/* Errores */}
                            {resultado.errores.length > 0 && (
                                <Alert variant="destructive">
                                    <AlertCircle className="h-4 w-4" />
                                    <AlertDescription>
                                        <div className="font-medium mb-2">Errores encontrados:</div>
                                        <div className="max-h-32 overflow-y-auto text-sm space-y-1">
                                            {resultado.errores.map((err, idx) => (
                                                <div key={idx}>
                                                    <span className="font-medium">Fila {err.fila}:</span> {err.error}
                                                </div>
                                            ))}
                                        </div>
                                    </AlertDescription>
                                </Alert>
                            )}
                        </div>
                    )}

                    {/* Botón cerrar */}
                    <div className="flex justify-end pt-4 border-t">
                        <Button variant="outline" onClick={handleCerrar}>
                            {resultado ? 'Cerrar' : 'Cancelar'}
                        </Button>
                    </div>
                </div>
            </DialogContent>
        </Dialog>
    );
}

export default ImportarOPsModal;
