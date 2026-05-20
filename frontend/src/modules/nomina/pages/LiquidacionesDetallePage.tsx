import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import {
    Card,
    CardContent,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow
} from '@/components/ui/table';
import {
    Download,
    ChevronLeft,
    Loader2,
    User,
} from 'lucide-react';
import { toast } from 'sonner';
import api from '@/services/api';

interface NominaApiItem {
    id: number;
    empleado_id?: number;
    empleado_nombre?: string;
    nombre_completo?: string;
    primer_nombre?: string;
    primer_apellido?: string;
    empleado_identificacion?: string;
    numero_documento?: string;
    salario_base?: number;
    dias_trabajados?: number;
    dias_laborados?: number;
    total_devengados?: number;
    total_devengado?: number;
    total_deducciones?: number;
    neto_pagar?: number;
    total_neto?: number;
}

interface Liquidacion {
    id: number;
    empleado_id?: number;
    empleado_nombre: string;
    empleado_identificacion: string;
    salario_base: number;
    dias_trabajados: number;
    total_devengado: number;
    total_deducciones: number;
    total_neto: number;
}

export const LiquidacionesDetallePage: React.FC = () => {
    const { periodId } = useParams<{ periodId: string }>();
    const [liquidaciones, setLiquidaciones] = useState<Liquidacion[]>([]);
    const [loading, setLoading] = useState(true);
    const [descargando, setDescargando] = useState<number | null>(null);

    const cargarLiquidaciones = async () => {
        setLoading(true);
        try {
            const response = await api.get(`/nomina/periodos/${periodId}/nominas/`);
            const raw = response.data;
            // Normalizar: puede venir como array o como {results: []}
            const nominas = Array.isArray(raw) ? raw : (raw.results ?? []);
            setLiquidaciones(nominas.map((n: NominaApiItem) => ({
                id: n.id,
                empleado_id: n.empleado_id,
                empleado_nombre: n.empleado_nombre ?? n.nombre_completo ?? `${n.primer_nombre ?? ''} ${n.primer_apellido ?? ''}`.trim(),
                empleado_identificacion: n.empleado_identificacion ?? n.numero_documento ?? '',
                salario_base: n.salario_base ?? 0,
                dias_trabajados: n.dias_trabajados ?? n.dias_laborados ?? 30,
                total_devengado: n.total_devengados ?? n.total_devengado ?? 0,
                total_deducciones: n.total_deducciones ?? 0,
                total_neto: n.neto_pagar ?? n.total_neto ?? 0,
            })));
        } catch (err: unknown) {
            toast.error("Error al cargar las liquidaciones del periodo");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (periodId) cargarLiquidaciones();
    }, [periodId]);

    const handleDescargarDesprendible = async (id: number) => {
        setDescargando(id);
        try {
            const response = await api.get(`/nomina/nominas-empleados/${id}/desprendible/`, {
                responseType: 'blob'
            });
            const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `desprendible_${id}.pdf`);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);
        } catch (err: unknown) {
            toast.error("Error al generar el desprendible");
        } finally {
            setDescargando(null);
        }
    };

    const formatCurrency = (value: number) => {
        return new Intl.NumberFormat('es-CO', {
            style: 'currency',
            currency: 'COP',
            minimumFractionDigits: 2
        }).format(value);
    };

    return (
        <div className="space-y-6 animate-in fade-in duration-500">
            <div className="flex items-center gap-4">
                <Button
                    variant="outline"
                    size="icon"
                    onClick={() => window.history.back()}
                    className="rounded-full"
                >
                    <ChevronLeft className="h-5 w-5" />
                </Button>
                <div>
                    <h1 className="text-2xl font-bold text-nomina-text">Liquidaciones del Periodo</h1>
                    <p className="text-nomina-text-muted">Listado detallado por empleado para el periodo seleccionado.</p>
                </div>
            </div>

            <Card className="border-none shadow-sm">
                <CardContent className="p-0">
                    {loading ? (
                        <div className="flex flex-col items-center justify-center p-12 space-y-4">
                            <Loader2 className="h-8 w-8 animate-spin text-nomin-accent-copper" />
                            <p className="text-gray-500 font-medium">Cargando liquidaciones...</p>
                        </div>
                    ) : (
                        <Table>
                            <TableHeader className="bg-slate-50">
                                <TableRow>
                                    <TableHead className="font-semibold">Empleado</TableHead>
                                    <TableHead className="font-semibold text-center">Días</TableHead>
                                    <TableHead className="font-semibold text-right">Devengado</TableHead>
                                    <TableHead className="font-semibold text-right">Deducciones</TableHead>
                                    <TableHead className="font-semibold text-right">Neto Pagado</TableHead>
                                    <TableHead className="text-right font-semibold">Acciones</TableHead>
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {liquidaciones.length === 0 ? (
                                    <TableRow>
                                        <TableCell colSpan={6} className="h-32 text-center text-nomina-text-muted dark:text-nomina-text-muted italic">
                                            No se han generado liquidaciones para este periodo.
                                        </TableCell>
                                    </TableRow>
                                ) : (
                                    liquidaciones.map((liq) => (
                                        <TableRow key={liq.id}>
                                            <TableCell>
                                                <div className="flex items-center gap-3">
                                                    <div className="h-8 w-8 rounded-full bg-slate-100 dark:bg-slate-800 flex items-center justify-center">
                                                        <User className="h-4 w-4 text-nomina-text-secondary dark:text-nomina-text-muted" />
                                                    </div>
                                                    <div>
                                                        <div className="font-bold text-nomina-text dark:text-slate-100">{liq.empleado_nombre}</div>
                                                        <div className="text-xs text-nomina-text-muted dark:text-nomina-text-muted">{liq.empleado_identificacion}</div>
                                                    </div>
                                                </div>
                                            </TableCell>
                                            <TableCell className="text-center font-medium">{liq.dias_trabajados}</TableCell>
                                            <TableCell className="text-right text-green-700 dark:text-green-400 font-medium">{formatCurrency(liq.total_devengado)}</TableCell>
                                            <TableCell className="text-right text-red-700 dark:text-red-400 font-medium">{formatCurrency(liq.total_deducciones)}</TableCell>
                                            <TableCell className="text-right font-bold text-indigo-700 dark:text-indigo-400">{formatCurrency(liq.total_neto)}</TableCell>
                                            <TableCell className="text-right">
                                                <div className="flex items-center justify-end gap-2">
                                                    <Button
                                                        variant="outline"
                                                        size="sm"
                                                        className="text-indigo-600 border-indigo-200 hover:bg-indigo-50 gap-2"
                                                        onClick={() => handleDescargarDesprendible(liq.id)}
                                                        disabled={descargando === liq.id}
                                                    >
                                                        {descargando === liq.id ? <Loader2 className="h-3 w-3 animate-spin" /> : <Download className="h-3 w-3" />}
                                                        Desprendible
                                                    </Button>

                                                </div>
                                            </TableCell>
                                        </TableRow>
                                    ))
                                )}
                            </TableBody>
                        </Table>
                    )}
                </CardContent>
            </Card>


        </div>
    );
};

export default LiquidacionesDetallePage;
