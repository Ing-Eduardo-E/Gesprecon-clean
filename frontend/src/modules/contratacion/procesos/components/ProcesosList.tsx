/**
 * Tabla de procesos de contratación con filtros, búsqueda y paginación
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@/components/ui/table';
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import {
    MoreHorizontal,
    Eye,
    Edit,
    Trash2,
    FileText,
    Loader2,
    Search,
    Filter,
    ChevronLeft,
    ChevronRight,
    Copy,
} from 'lucide-react';
import { useProcesos } from '../../hooks/useProcesos';
import type { ProcesoResumen } from '../../types/procesoApi.types';
import { ClonarProcesoModal } from './ClonarProcesoModal';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';

// ============================================================================
// Tipos de Filtro
// ============================================================================

export interface ProcesosFilters {
    page?: number;
    page_size?: number;
    search?: string;
    estado?: string;
    tipo_contratacion?: string;
    modalidad_seleccion?: string;
    ordering?: string;
}

// ============================================================================
// Props
// ============================================================================

interface ProcesosListProps {
    onProcesoClick?: (proceso: ProcesoResumen) => void;
    enableActions?: boolean;
    filters?: Partial<ProcesosFilters>;
}

// ============================================================================
// Componente Principal
// ============================================================================

export function ProcesosList({
    onProcesoClick,
    enableActions = true,
    filters: externalFilters,
}: ProcesosListProps) {
    const navigate = useNavigate();

    // Estado para modal clonar
    const [procesoAClonar, setProcesoAClonar] = useState<ProcesoResumen | null>(null);

    // Estado local para filtros
    const [localFilters, setLocalFilters] = useState<ProcesosFilters>({
        page: 1,
        page_size: 10,
        ordering: '-fecha_creacion',
        ...externalFilters,
    });

    const [searchTerm, setSearchTerm] = useState('');
    const [showFilters, setShowFilters] = useState(false);

    // Hooks
    const { data, isLoading, error } = useProcesos(localFilters);

    // =========================================================================
    // Handlers
    // =========================================================================

    const handleSearch = () => {
        setLocalFilters(prev => ({
            ...prev,
            search: searchTerm || undefined,
            page: 1,
        }));
    };

    const handleFilterChange = (key: keyof ProcesosFilters, value: string | number | undefined) => {
        setLocalFilters(prev => ({
            ...prev,
            [key]: value || undefined,
            page: 1,
        }));
    };

    const handlePageChange = (newPage: number) => {
        setLocalFilters(prev => ({ ...prev, page: newPage }));
    };

    const handleRowClick = (proceso: ProcesoResumen) => {
        if (onProcesoClick) {
            onProcesoClick(proceso);
        } else {
            navigate(`/dashboard/contratacion/procesos/${proceso.id}`);
        }
    };

    const handleVerDocumentos = (id: number, e: React.MouseEvent) => {
        e.stopPropagation();
        navigate(`/dashboard/contratacion/procesos/${id}?tab=documentos`);
    };

    // =========================================================================
    // Helpers
    // =========================================================================

    const formatDate = (dateString: string) => {
        try {
            return format(new Date(dateString), 'dd/MM/yyyy', { locale: es });
        } catch {
            return dateString;
        }
    };

    const getEstadoBadgeVariant = (estado: string): string => {
        const estadoLower = estado?.toLowerCase() || '';
        if (estadoLower.includes('borrador')) return 'secondary';
        if (estadoLower.includes('adjudicado')) return 'success';
        if (estadoLower.includes('susp')) return 'warning';
        if (estadoLower.includes('term') || estadoLower.includes('liq')) return 'default';
        if (estadoLower.includes('cancel')) return 'destructive';
        return 'info';
    };

    // =========================================================================
    // Paginación
    // =========================================================================

    const totalPages = data ? Math.ceil(data.count / (localFilters.page_size || 10)) : 0;
    const currentPage = localFilters.page || 1;

    // =========================================================================
    // Render
    // =========================================================================

    return (
        <>
        <div className="space-y-4">
            {/* Barra de búsqueda y filtros */}
            <div className="flex items-center gap-2">
                <div className="flex-1 flex items-center gap-2">
                    <div className="relative flex-1 max-w-md">
                        <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                        <Input
                            placeholder="Buscar por número o objeto del proceso..."
                            value={searchTerm}
                            onChange={(e) => setSearchTerm(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                            className="pl-8"
                        />
                    </div>
                    <Button onClick={handleSearch} size="sm">
                        Buscar
                    </Button>
                </div>

                <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setShowFilters(!showFilters)}
                >
                    <Filter className="h-4 w-4 mr-2" />
                    Filtros
                </Button>
            </div>

            {/* Panel de filtros avanzados */}
            {showFilters && (
                <div className="border rounded-lg p-4 space-y-4 bg-muted/50">
                    <div className="grid grid-cols-1 gap-4">
                        {/* Se podrian añadir filtros especificos como estado, tipo, etc */}
                        <p className="text-sm text-muted-foreground">Más filtros de proceso proximamente...</p>
                    </div>

                    <div className="flex justify-end">
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                                setLocalFilters({
                                    page: 1,
                                    page_size: 10,
                                    ordering: '-fecha_creacion',
                                });
                                setSearchTerm('');
                            }}
                        >
                            Limpiar filtros
                        </Button>
                    </div>
                </div>
            )}

            {/* Tabla */}
            <div className="border rounded-lg">
                {isLoading ? (
                    <div className="flex items-center justify-center py-12">
                        <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    </div>
                ) : error ? (
                    <div className="flex items-center justify-center py-12 text-destructive">
                        Error al cargar procesos: {error.message}
                    </div>
                ) : !data || data.results.length === 0 ? (
                    <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
                        <FileText className="h-12 w-12 mb-4 opacity-50" />
                        <p>No se encontraron procesos</p>
                    </div>
                ) : (
                    <>
                        <Table>
                            <TableHeader>
                                <TableRow>
                                    <TableHead>Número</TableHead>
                                    <TableHead>Objeto</TableHead>
                                    <TableHead>Etapa Actual</TableHead>
                                    <TableHead>Tipo</TableHead>
                                    <TableHead>Modalidad</TableHead>
                                    <TableHead>Estado</TableHead>
                                    <TableHead>Fecha Creación</TableHead>
                                    {enableActions && <TableHead className="w-[50px]"></TableHead>}
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {data.results.map((proceso) => (
                                    <TableRow
                                        key={proceso.id}
                                        className="cursor-pointer hover:bg-muted/50"
                                        onClick={() => handleRowClick(proceso)}
                                    >
                                        <TableCell className="font-medium">
                                            {proceso.numero_proceso || 'Borrador'}
                                        </TableCell>
                                        <TableCell className="max-w-[300px]">
                                            <div className="truncate" title={proceso.objeto_contrato}>
                                                {proceso.objeto_contrato}
                                            </div>
                                        </TableCell>
                                        <TableCell className="text-sm">
                                            {proceso.etapa_actual?.replace(/_/g, ' ') || 'N/A'}
                                        </TableCell>
                                        <TableCell className="text-sm">
                                            {proceso.tipo_contratacion?.replace(/_/g, ' ') || 'N/A'}
                                        </TableCell>
                                        <TableCell className="text-sm">
                                            {proceso.modalidad_seleccion?.replace(/_/g, ' ') || 'N/A'}
                                        </TableCell>
                                        <TableCell>
                                            <Badge variant={getEstadoBadgeVariant(proceso.estado)}>
                                                {proceso.estado?.replace(/_/g, ' ') || 'N/A'}
                                            </Badge>
                                        </TableCell>
                                        <TableCell>{formatDate(proceso.fecha_creacion)}</TableCell>
                                        {enableActions && (
                                            <TableCell>
                                                <DropdownMenu>
                                                    <DropdownMenuTrigger asChild onClick={(e) => e.stopPropagation()}>
                                                        <Button variant="ghost" size="sm">
                                                            <MoreHorizontal className="h-4 w-4" />
                                                        </Button>
                                                    </DropdownMenuTrigger>
                                                    <DropdownMenuContent align="end">
                                                        <DropdownMenuLabel>Acciones</DropdownMenuLabel>
                                                        <DropdownMenuSeparator />
                                                        <DropdownMenuItem
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                handleRowClick(proceso);
                                                            }}
                                                        >
                                                            <Eye className="h-4 w-4 mr-2" />
                                                            Ver detalle
                                                        </DropdownMenuItem>
                                                        <DropdownMenuItem
                                                            onClick={(e) => handleVerDocumentos(proceso.id, e)}
                                                        >
                                                            <FileText className="h-4 w-4 mr-2" />
                                                            Ver documentos
                                                        </DropdownMenuItem>
                                                        <DropdownMenuItem
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                navigate(`/dashboard/contratacion/procesos/${proceso.id}/editar`);
                                                            }}
                                                        >
                                                            <Edit className="h-4 w-4 mr-2" />
                                                            Editar
                                                        </DropdownMenuItem>
                                                        <DropdownMenuSeparator />
                                                        <DropdownMenuItem
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                setProcesoAClonar(proceso);
                                                            }}
                                                        >
                                                            <Copy className="h-4 w-4 mr-2 text-teal-600" />
                                                            Clonar proceso
                                                        </DropdownMenuItem>
                                                    </DropdownMenuContent>
                                                </DropdownMenu>
                                            </TableCell>
                                        )}
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>

                        {/* Paginación */}
                        {totalPages > 1 && (
                            <div className="flex items-center justify-between px-4 py-3 border-t">
                                <div className="text-sm text-muted-foreground">
                                    Mostrando {((currentPage - 1) * (localFilters.page_size || 10)) + 1} -{' '}
                                    {Math.min(currentPage * (localFilters.page_size || 10), data.count)} de{' '}
                                    {data.count} procesos
                                </div>
                                <div className="flex items-center gap-2">
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        onClick={() => handlePageChange(currentPage - 1)}
                                        disabled={currentPage === 1}
                                    >
                                        <ChevronLeft className="h-4 w-4" />
                                        Anterior
                                    </Button>
                                    <div className="text-sm">
                                        Página {currentPage} de {totalPages}
                                    </div>
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        onClick={() => handlePageChange(currentPage + 1)}
                                        disabled={currentPage === totalPages}
                                    >
                                        Siguiente
                                        <ChevronRight className="h-4 w-4" />
                                    </Button>
                                </div>
                            </div>
                        )}
                    </>
                )}
            </div>
        </div>

        {/* Modal Clonar */}
        <ClonarProcesoModal
            proceso={procesoAClonar}
            open={procesoAClonar !== null}
            onOpenChange={open => { if (!open) setProcesoAClonar(null); }}
        />
        </>
    );
}
