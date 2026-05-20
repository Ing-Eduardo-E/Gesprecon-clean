/**
 * Componente para listar Obligaciones Presupuestales
 * REFACTORIZADO para cumplir regla 400 líneas máximo
 * Con soporte dark mode - estilo unificado con CDPs
 * Búsqueda dinámica con debounce (igual que CDPs)
 */
import { useState, useEffect } from 'react';
import { Plus, Download, ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, Search, X, Loader2 } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useObligaciones } from '../../hooks/useObligaciones';
import TablaObligaciones from './ui/TablaObligaciones';

interface ListaObligacionesProps {
  onCrearNueva?: () => void;
  onVerDetalle?: (id: number) => void;
  onEditar?: (id: number) => void;
  onCausar?: (id: number) => void;
  onAnular?: (id: number) => void;
  onDescargarPDF?: (id: number) => void;
}

export default function ListaObligaciones({
  onCrearNueva,
  onVerDetalle,
  onEditar,
  onCausar,
  onAnular,
  onDescargarPDF
}: ListaObligacionesProps) {
  // Estado de paginación
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  // Estado de búsqueda con debounce
  const [searchTerm, setSearchTermInternal] = useState('');
  const [searchTermDebounciado, setSearchTermDebounciado] = useState('');
  const [filtroEstado, setFiltroEstado] = useState<string>('todos');

  // Debounce para el término de búsqueda (300ms)
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearchTermDebounciado(searchTerm);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  // Wrapper para setSearchTerm que también resetea la página
  const setSearchTerm = (value: string) => {
    setSearchTermInternal(value);
    setCurrentPage(1);
  };

  // Obtener datos con paginación y búsqueda del backend
  const { data: obligacionesResponse, isLoading, isFetching, error } = useObligaciones({
    page: currentPage,
    page_size: pageSize,
    search: searchTermDebounciado || undefined,
    estado: filtroEstado !== 'todos' ? filtroEstado as 'ELABORADA' | 'CAUSADA' | 'ANULADA' : undefined
  });

  // Extraer datos de respuesta paginada
  const obligaciones = obligacionesResponse?.results || [];
  const totalOps = obligacionesResponse?.count || 0;
  const totalPages = Math.ceil(totalOps / pageSize);

  // Solo mostrar estado de carga inicial (sin datos previos)
  const isInitialLoading = isLoading && !obligacionesResponse;

  // Handlers de paginación
  const handlePageChange = (page: number) => {
    if (page >= 1 && page <= totalPages) {
      setCurrentPage(page);
    }
  };

  const handlePageSizeChange = (size: string) => {
    setPageSize(Number(size));
    setCurrentPage(1); // Reset a primera página
  };

  if (isInitialLoading) {
    return (
      <Card className="gesprecon-card-transparent border-0 shadow-gesprecon-md">
        <CardContent className="flex items-center justify-center h-64">
          <div className="text-center">
            <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600 dark:border-blue-400 mx-auto mb-3"></div>
            <p className="text-pres-text-secondary font-medium">Cargando obligaciones...</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="gesprecon-card-transparent border-0 shadow-gesprecon-md">
        <CardContent className="flex items-center justify-center h-64">
          <div className="text-center">
            <p className="text-red-600 dark:text-red-400 font-semibold">Error al cargar las obligaciones</p>
            <p className="text-pres-text-muted text-sm mt-2">
              {error instanceof Error ? error.message : 'Error desconocido'}
            </p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header con título y botón crear - estilo GESPRECON */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-2xl font-bold text-pres-text">Obligaciones Presupuestales</h2>
          <p className="text-pres-text-secondary mt-1">
            Gestión de OPs - Total: <span className="font-semibold">{totalOps}</span> obligaciones
          </p>
        </div>

        {onCrearNueva && (
          <Button
            onClick={onCrearNueva}
            className="gap-2 transition-all duration-200 hover:scale-[1.02] shadow-md hover:shadow-lg"
          >
            <Plus className="h-4 w-4" />
            Nueva OP
          </Button>
        )}
      </div>

      {/* Controles y filtros con estilo GESPRECON */}
      <Card className="gesprecon-card-transparent border-0 shadow-gesprecon-md hover:shadow-gesprecon-lg transition-shadow duration-300">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg font-bold text-pres-text">Filtros de Búsqueda</CardTitle>
            <Button
              variant="outline"
              size="sm"
              className="gap-2 transition-all duration-200 hover:shadow-md"
            >
              <Download className="h-4 w-4" />
              Exportar
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col md:flex-row gap-4">
            {/* Campo de búsqueda con debounce */}
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-pres-text-muted" />
              <Input
                placeholder="Buscar por número OP, RP, beneficiario, objeto..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 pr-10 h-10 bg-pres-bg-card border-pres-border"
              />
              {/* Spinner de carga inline durante búsqueda */}
              {isFetching && searchTerm && (
                <Loader2 className="absolute right-10 top-1/2 transform -translate-y-1/2 h-4 w-4 text-blue-500 animate-spin" />
              )}
              {searchTerm && (
                <button
                  onClick={() => setSearchTerm('')}
                  className="absolute right-3 top-1/2 transform -translate-y-1/2 text-pres-text-muted hover:text-pres-text-secondary"
                  title="Limpiar búsqueda"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            {/* Filtro por estado */}
            <Select value={filtroEstado} onValueChange={(value) => { setFiltroEstado(value); setCurrentPage(1); }}>
              <SelectTrigger className="w-full md:w-[180px] h-10 bg-pres-bg-card">
                <SelectValue placeholder="Estado" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="todos">Todos los estados</SelectItem>
                <SelectItem value="ELABORADA">Elaborada</SelectItem>
                <SelectItem value="CAUSADA">Causada</SelectItem>
                <SelectItem value="ANULADA">Anulada</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Indicador de búsqueda activa */}
          {searchTermDebounciado && !isFetching && (
            <div className="mt-3 flex items-center gap-2 text-sm">
              <span className="text-pres-text-muted">
                Resultados para: <span className="font-medium text-blue-600 dark:text-blue-400">"{searchTermDebounciado}"</span>
              </span>
              {obligaciones.length > 0 && obligaciones[0]?.numero_op?.toLowerCase() === searchTermDebounciado.toLowerCase() && (
                <span className="px-2 py-0.5 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 text-xs rounded-full">
                  Coincidencia exacta
                </span>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Tabla de obligaciones */}
      <TablaObligaciones
        obligaciones={obligaciones}
        cargando={isLoading}
        onVerDetalle={onVerDetalle || (() => { })}
        onEditar={onEditar || (() => { })}
        onCausar={onCausar || (() => { })}
        onAnular={onAnular || (() => { })}
        onDescargarPDF={onDescargarPDF || (() => { })}
      />

      {/* Controles de Paginación */}
      <div className="flex items-center justify-between bg-pres-bg-card rounded-lg border border-pres-border px-4 py-3 shadow-sm transition-colors">
        {/* Selector de registros por página */}
        <div className="flex items-center gap-3">
          <span className="text-sm text-pres-text-secondary">Mostrar</span>
          <Select value={pageSize.toString()} onValueChange={handlePageSizeChange}>
            <SelectTrigger className="w-[80px] h-8">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="5">5</SelectItem>
              <SelectItem value="10">10</SelectItem>
              <SelectItem value="20">20</SelectItem>
              <SelectItem value="50">50</SelectItem>
              <SelectItem value="100">100</SelectItem>
            </SelectContent>
          </Select>
          <span className="text-sm text-pres-text-secondary">por página</span>
        </div>

        {/* Info de página actual */}
        <div className="text-sm text-pres-text-secondary">
          Mostrando {obligaciones.length > 0 ? ((currentPage - 1) * pageSize) + 1 : 0} - {Math.min(currentPage * pageSize, totalOps)} de {totalOps}
        </div>

        {/* Navegación de páginas */}
        <div className="flex items-center gap-1">
          {/* Primera página */}
          <Button
            variant="outline"
            size="sm"
            className="h-8 w-8 p-0"
            onClick={() => handlePageChange(1)}
            disabled={currentPage === 1}
          >
            <ChevronsLeft className="h-4 w-4" />
          </Button>

          {/* Anterior */}
          <Button
            variant="outline"
            size="sm"
            className="h-8 w-8 p-0"
            onClick={() => handlePageChange(currentPage - 1)}
            disabled={currentPage === 1}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>

          {/* Número de página actual */}
          <span className="px-3 text-sm font-medium text-pres-text">
            Página {currentPage} de {totalPages || 1}
          </span>

          {/* Siguiente */}
          <Button
            variant="outline"
            size="sm"
            className="h-8 w-8 p-0"
            onClick={() => handlePageChange(currentPage + 1)}
            disabled={currentPage >= totalPages}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>

          {/* Última página */}
          <Button
            variant="outline"
            size="sm"
            className="h-8 w-8 p-0"
            onClick={() => handlePageChange(totalPages)}
            disabled={currentPage >= totalPages}
          >
            <ChevronsRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
