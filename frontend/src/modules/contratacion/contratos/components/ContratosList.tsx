/**
 * Tabla de contratos con filtros, búsqueda y paginación
 * Basado en: frontend/src/modules/presupuestal/registros/components/RPsTable.tsx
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
} from 'lucide-react';
import { useContratos, useEliminarContrato } from '../hooks/useContratos';
import type { ContratosFilters, Contrato } from '../types/contrato.types';
import {
  ESTADO_CONTRATO_LABELS,
  ESTADO_CONTRATO_COLORS,
  TIPO_CONTRATACION_LABELS,
  MODALIDAD_SELECCION_LABELS,
  ESTADO_CONTRATO_OPTIONS,
  TIPO_CONTRATACION_OPTIONS,
  MODALIDAD_SELECCION_OPTIONS,
} from '../types/contrato.types';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';

// ============================================================================
// Props
// ============================================================================

interface ContratosListProps {
  onContratoClick?: (contrato: Contrato) => void;
  enableActions?: boolean;
  filters?: Partial<ContratosFilters>;
}

// ============================================================================
// Componente Principal
// ============================================================================

export function ContratosList({
  onContratoClick,
  enableActions = true,
  filters: externalFilters,
}: ContratosListProps) {
  const navigate = useNavigate();

  // Estado local para filtros
  const [localFilters, setLocalFilters] = useState<ContratosFilters>({
    page: 1,
    page_size: 10,
    ordering: '-fecha_creacion',
    ...externalFilters,
  });

  const [searchTerm, setSearchTerm] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  // Hooks
  const { data, isLoading, error } = useContratos(localFilters);
  const eliminarMutation = useEliminarContrato();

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

  const handleFilterChange = (key: keyof ContratosFilters, value: ContratosFilters[keyof ContratosFilters]) => {
    setLocalFilters(prev => ({
      ...prev,
      [key]: value || undefined,
      page: 1,
    }));
  };

  const handlePageChange = (newPage: number) => {
    setLocalFilters(prev => ({ ...prev, page: newPage }));
  };

  const handleRowClick = (contrato: Contrato) => {
    if (onContratoClick) {
      onContratoClick(contrato);
    } else {
      navigate(`/contratacion/contratos/${contrato.id}`);
    }
  };

  const handleEliminar = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();

    if (window.confirm('¿Está seguro de eliminar este contrato?')) {
      await eliminarMutation.mutateAsync(id);
    }
  };

  const handleVerDocumentos = (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    navigate(`/contratacion/contratos/${id}?tab=documentos`);
  };

  // =========================================================================
  // Helpers
  // =========================================================================

  const formatCurrency = (value: string | number) => {
    const num = typeof value === 'string' ? parseFloat(value) : value;
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num);
  };

  const formatDate = (dateString: string) => {
    try {
      return format(new Date(dateString), 'dd/MM/yyyy', { locale: es });
    } catch {
      return dateString;
    }
  };

  const getEstadoBadgeVariant = (estado: string): string => {
    const color = ESTADO_CONTRATO_COLORS[estado as keyof typeof ESTADO_CONTRATO_COLORS];

    const variantMap: Record<string, string> = {
      gray: 'secondary',
      yellow: 'warning',
      blue: 'info',
      indigo: 'default',
      green: 'success',
      orange: 'warning',
      purple: 'default',
      cyan: 'info',
      red: 'destructive',
    };

    return variantMap[color] || 'default';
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
    <div className="space-y-4">
      {/* Barra de búsqueda y filtros */}
      <div className="flex items-center gap-2">
        <div className="flex-1 flex items-center gap-2">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Buscar por número o objeto del contrato..."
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
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Estado */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Estado</label>
              <Select
                value={localFilters.estado as string || 'all'}
                onValueChange={(value) =>
                  handleFilterChange('estado', value === 'all' ? undefined : value)
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Todos los estados" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todos los estados</SelectItem>
                  {ESTADO_CONTRATO_OPTIONS.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Tipo de contratación */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Tipo de Contratación</label>
              <Select
                value={localFilters.tipo_contratacion || 'all'}
                onValueChange={(value) =>
                  handleFilterChange('tipo_contratacion', value === 'all' ? undefined : value)
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Todos los tipos" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todos los tipos</SelectItem>
                  {TIPO_CONTRATACION_OPTIONS.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Modalidad de selección */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Modalidad de Selección</label>
              <Select
                value={localFilters.modalidad_seleccion || 'all'}
                onValueChange={(value) =>
                  handleFilterChange('modalidad_seleccion', value === 'all' ? undefined : value)
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Todas las modalidades" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todas las modalidades</SelectItem>
                  {MODALIDAD_SELECCION_OPTIONS.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Botón limpiar filtros */}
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
            Error al cargar contratos: {error.message}
          </div>
        ) : !data || data.results.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
            <FileText className="h-12 w-12 mb-4 opacity-50" />
            <p>No se encontraron contratos</p>
          </div>
        ) : (
          <>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Número</TableHead>
                  <TableHead>Objeto</TableHead>
                  <TableHead>Contratista</TableHead>
                  <TableHead>Valor Total</TableHead>
                  <TableHead>Tipo</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead>Fecha Suscripción</TableHead>
                  {enableActions && <TableHead className="w-[50px]"></TableHead>}
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.results.map((contrato) => (
                  <TableRow
                    key={contrato.id}
                    className="cursor-pointer hover:bg-muted/50"
                    onClick={() => handleRowClick(contrato)}
                  >
                    <TableCell className="font-medium">
                      {contrato.numero_contrato}
                    </TableCell>
                    <TableCell className="max-w-[300px]">
                      <div className="truncate" title={contrato.objeto_contractual}>
                        {contrato.objeto_contractual}
                      </div>
                    </TableCell>
                    <TableCell>
                      {contrato.contratista_data?.nombre_completo || `ID: ${contrato.contratista}`}
                    </TableCell>
                    <TableCell>{formatCurrency(contrato.valor_total)}</TableCell>
                    <TableCell className="text-sm">
                      {TIPO_CONTRATACION_LABELS[contrato.tipo_contratacion]}
                    </TableCell>
                    <TableCell>
                      <Badge variant={getEstadoBadgeVariant(contrato.estado)}>
                        {ESTADO_CONTRATO_LABELS[contrato.estado]}
                      </Badge>
                    </TableCell>
                    <TableCell>{formatDate(contrato.fecha_suscripcion)}</TableCell>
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
                                handleRowClick(contrato);
                              }}
                            >
                              <Eye className="h-4 w-4 mr-2" />
                              Ver detalle
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={(e) => handleVerDocumentos(contrato.id, e)}
                            >
                              <FileText className="h-4 w-4 mr-2" />
                              Ver documentos
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={(e) => {
                                e.stopPropagation();
                                navigate(`/contratacion/contratos/${contrato.id}/editar`);
                              }}
                            >
                              <Edit className="h-4 w-4 mr-2" />
                              Editar
                            </DropdownMenuItem>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem
                              className="text-destructive"
                              onClick={(e) => handleEliminar(contrato.id, e)}
                              disabled={contrato.estado !== 'BORRADOR'}
                            >
                              <Trash2 className="h-4 w-4 mr-2" />
                              Eliminar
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
                  {data.count} contratos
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
  );
}
