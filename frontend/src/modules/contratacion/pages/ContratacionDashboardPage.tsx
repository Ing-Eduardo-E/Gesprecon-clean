import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';

import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import { FileSearch, ArrowRight, Settings2 } from 'lucide-react';
import { procesoService } from '../services/procesoService';
import { AsistentePrecontractual } from '../components/wizard/AsistentePrecontractual';
import { BuscadorSecopModal } from '../components/wizard/BuscadorSecopModal';
import { ProcesosList } from '../procesos/components/ProcesosList';
import type { CDPDisponible, RPDisponible } from '../types/procesoApi.types';
import type { DatosPrellenadosDesdeSecop, ContratoSecop } from '../types/secopConsulta.types';

export function ContratacionDashboardPage() {
    const navigate = useNavigate();

    const queryClient = useQueryClient();

    // Queries para CDPs y RPs disponibles
    const { data: cdps = [], isLoading: loadingCdps } = useQuery<CDPDisponible[]>({
        queryKey: ['contratacion', 'cdps_disponibles'],
        queryFn: procesoService.getCdpsDisponibles,
        staleTime: 2 * 60 * 1000,
    });

    const { data: rps = [], isLoading: loadingRps } = useQuery<RPDisponible[]>({
        queryKey: ['contratacion', 'rps_disponibles'],
        queryFn: procesoService.getRpsDisponibles,
        staleTime: 2 * 60 * 1000,
    });

    const [selectedCdp, setSelectedCdp] = useState<string>('');
    const [selectedRp, setSelectedRp] = useState<string>('');
    const [isAsistenteOpen, setIsAsistenteOpen] = useState(false);

    // Estado para el buscador SECOP
    const [isBuscadorSecopOpen, setIsBuscadorSecopOpen] = useState(false);
    const [datosSecopInicial, setDatosSecopInicial] = useState<DatosPrellenadosDesdeSecop | null>(null);

    const handleOpenAsistente = () => {
        if (selectedCdp) {
            setDatosSecopInicial(null); // Sin datos SECOP: proceso normal
            setIsAsistenteOpen(true);
        }
    };

    /** Se llama cuando el usuario elige un contrato del buscador SECOP */
    const handleSeleccionarDesdeSECOP = (
        datos: DatosPrellenadosDesdeSecop,
        _contrato: ContratoSecop
    ) => {
        setDatosSecopInicial(datos);
        // Si ya tiene un CDP seleccionado abrimos el asistente directamente
        if (selectedCdp) {
            setIsAsistenteOpen(true);
        } else {
            // Si no hay CDP, pedimos que seleccione uno antes de abrir el asistente.
            // Se mantiene en el dashboard con un indicador visual.
            setIsAsistenteOpen(false);
        }
    };


    return (
        <div className="space-y-6 animate-in fade-in duration-500">

            {/* Banner: datos pre-llenados del SECOP esperando CDP */}
            {datosSecopInicial && !isAsistenteOpen && (
                <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-700 rounded-lg px-5 py-3 flex items-center gap-3">
                    <FileSearch className="w-5 h-5 text-blue-600 dark:text-blue-400 shrink-0" />
                    <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-blue-800 dark:text-blue-300">
                            Proceso SECOP seleccionado — seleccione un CDP para continuar
                        </p>
                        <p className="text-xs text-blue-600 dark:text-blue-400 truncate">
                            {datosSecopInicial.objetoContrato}
                        </p>
                    </div>
                    <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => setDatosSecopInicial(null)}
                        className="text-blue-500 hover:text-blue-700 shrink-0"
                    >
                        Cancelar
                    </Button>
                </div>
            )}

            {/* Cards de Acciones Principales */}
            <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-4 gap-6">

                {/* Iniciar Proceso (CDP) */}
                <Card className="border-slate-200 dark:border-slate-800 shadow-sm hover:shadow-md transition-shadow">
                    <CardContent className="p-6 flex flex-col gap-4">
                        <div className="space-y-1">
                            <h2 className="text-xl font-semibold text-slate-900 dark:text-white">Iniciar Proceso Contractual</h2>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                Seleccione un CDP certificado disponible para iniciar la etapa precontractual y generar los documentos iniciales.
                            </p>
                        </div>

                        <Select value={selectedCdp} onValueChange={(v) => {
                            setSelectedCdp(v);
                            // Si ya hay datos SECOP, abrir asistente automáticamente
                            if (datosSecopInicial && v) {
                                setIsAsistenteOpen(true);
                            }
                        }}>
                            <SelectTrigger className="w-full bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700">
                                <SelectValue placeholder="Seleccione un CDP disponible" />
                            </SelectTrigger>
                            <SelectContent>
                                {loadingCdps && (
                                    <SelectItem value="loading" disabled>Cargando CDPs...</SelectItem>
                                )}
                                {!loadingCdps && cdps.length === 0 && (
                                    <SelectItem value="none" disabled>No hay CDPs disponibles</SelectItem>
                                )}
                                {cdps.map((c) => (
                                    <SelectItem key={c.id} value={c.id.toString()}>
                                        {c.numero_cdp} — ${parseFloat(c.disponible).toLocaleString('es-CO')}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>

                        <Button
                            className="bg-teal-600 hover:bg-teal-700 text-white w-full sm:w-auto self-start"
                            disabled={!selectedCdp}
                            onClick={handleOpenAsistente}
                        >
                            Continuar a Asistente
                        </Button>
                    </CardContent>
                </Card>

                {/* Firmar Contrato (RP) */}
                <Card className="border-slate-200 dark:border-slate-800 shadow-sm hover:shadow-md transition-shadow">
                    <CardContent className="p-6 flex flex-col gap-4">
                        <div className="space-y-1">
                            <h2 className="text-xl font-semibold text-slate-900 dark:text-white">Firmar Contrato (Desde RP)</h2>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                Seleccione un RP para ingresar al asistente, elaborar la Minuta y perfeccionar el contrato.
                            </p>
                        </div>

                        <Select value={selectedRp} onValueChange={setSelectedRp}>
                            <SelectTrigger className="w-full bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700">
                                <SelectValue placeholder="Seleccione un RP disponible" />
                            </SelectTrigger>
                            <SelectContent>
                                {loadingRps && (
                                    <SelectItem value="loading" disabled>Cargando RPs...</SelectItem>
                                )}
                                {!loadingRps && rps.length === 0 && (
                                    <SelectItem value="none" disabled>No hay RPs disponibles</SelectItem>
                                )}
                                {rps.map((r) => (
                                    <SelectItem key={r.id} value={r.id.toString()}>
                                        {r.numero_rp} — ${parseFloat(r.disponible).toLocaleString('es-CO')}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>

                        <Button
                            className="bg-teal-50 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300 hover:bg-teal-100 dark:hover:bg-teal-800/50 w-full sm:w-auto self-start border border-teal-200 dark:border-teal-800"
                            disabled={!selectedRp}
                            onClick={() => navigate(`/dashboard/contratacion/contratos/nuevo/${selectedRp}`)}
                        >
                            Generar Minuta
                        </Button>
                    </CardContent>
                </Card>

                {/* Consultar SECOP II */}
                <Card className="border-blue-200 dark:border-blue-800/50 shadow-sm hover:shadow-md transition-shadow bg-gradient-to-br from-blue-50 to-white dark:from-blue-900/10 dark:to-slate-900">
                    <CardContent className="p-6 flex flex-col gap-4">
                        <div className="space-y-1">
                            <div className="flex items-center gap-2">
                                <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-blue-100 dark:bg-blue-900/40">
                                    <FileSearch className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                                </div>
                                <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                                    Consultar SECOP II
                                </h2>
                            </div>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                Busque contratos reales de prestación de servicios publicados en el SECOP para usarlos como base de sus plantillas documentales.
                            </p>
                        </div>

                        <div className="text-xs text-blue-700 dark:text-blue-400 bg-blue-100/60 dark:bg-blue-900/20 rounded-md px-3 py-2">
                            Filtra automáticamente por: <strong>Contratación directa · Prestación de servicios</strong>
                        </div>

                        <Button
                            className="bg-blue-600 hover:bg-blue-700 text-white w-full sm:w-auto self-start"
                            onClick={() => setIsBuscadorSecopOpen(true)}
                        >
                            <FileSearch className="w-4 h-4 mr-2" />
                            Buscar en SECOP II
                        </Button>
                    </CardContent>
                </Card>

                {/* Plantillas y Configuración */}
                <Card className="border-violet-200 dark:border-violet-800/50 shadow-sm hover:shadow-md transition-shadow bg-gradient-to-br from-violet-50 to-white dark:from-violet-900/10 dark:to-slate-900">
                    <CardContent className="p-6 flex flex-col gap-4">
                        <div className="space-y-1">
                            <div className="flex items-center gap-2">
                                <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-violet-100 dark:bg-violet-900/40">
                                    <Settings2 className="w-4 h-4 text-violet-600 dark:text-violet-400" />
                                </div>
                                <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                                    Plantillas
                                </h2>
                            </div>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                Administre plantillas de proceso reutilizables y catálogos normativos (Ley 80 / SPD).
                            </p>
                        </div>

                        <div className="text-xs text-violet-700 dark:text-violet-400 bg-violet-100/60 dark:bg-violet-900/20 rounded-md px-3 py-2">
                            Plantillas de proceso · Catálogo de normas · Tipos de documento
                        </div>

                        <Button
                            variant="outline"
                            className="border-violet-300 text-violet-700 hover:bg-violet-50 dark:border-violet-700 dark:text-violet-300 dark:hover:bg-violet-900/30 w-full sm:w-auto self-start"
                            onClick={() => navigate('/dashboard/contratacion/configuracion')}
                        >
                            <Settings2 className="w-4 h-4 mr-2" />
                            Ir a Configuración
                        </Button>
                    </CardContent>
                </Card>
            </div>

            {/* Procesos de Contratación */}
            <div className="space-y-3 pt-4">
                <div className="flex items-center justify-between">
                    <h3 className="text-lg font-semibold text-slate-900 dark:text-white">Procesos de Contratación</h3>
                    <Button
                        variant="ghost"
                        size="sm"
                        className="text-teal-600 hover:text-teal-700 dark:text-teal-400"
                        onClick={() => navigate('/dashboard/contratacion/procesos')}
                    >
                        Ver todos
                        <ArrowRight className="w-4 h-4 ml-1" />
                    </Button>
                </div>
                <ProcesosList enableActions />
            </div>

            <AsistentePrecontractual
                open={isAsistenteOpen}
                onOpenChange={(open) => {
                    setIsAsistenteOpen(open);
                    if (!open) setDatosSecopInicial(null);
                }}
                cdpId={selectedCdp ? parseInt(selectedCdp, 10) : null}
                datosSecopInicial={datosSecopInicial}
                onSuccess={() => {
                    setSelectedCdp('');
                    setDatosSecopInicial(null);
                    // Refetch CDPs y procesos tras crear exitosamente
                    queryClient.invalidateQueries({ queryKey: ['contratacion', 'cdps_disponibles'] });
                    queryClient.invalidateQueries({ queryKey: ['contratacion', 'procesos_recientes'] });
                }}
            />

            <BuscadorSecopModal
                open={isBuscadorSecopOpen}
                onOpenChange={setIsBuscadorSecopOpen}
                onSeleccionar={handleSeleccionarDesdeSECOP}
            />
        </div>
    );
}

export default ContratacionDashboardPage;
