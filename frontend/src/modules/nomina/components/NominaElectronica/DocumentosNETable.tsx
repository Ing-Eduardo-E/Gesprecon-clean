/**
 * Tabla de Documentos de Nómina Electrónica
 * Lista documentos con acciones de envío y descarga
 */

import { useState } from 'react';
import {
  FileText,
  Send,
  Download,
  RefreshCw,
  Eye,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  XCircle,
  Clock,
  Loader2,
  MoreHorizontal,
  FileEdit,
} from 'lucide-react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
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
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from '@/components/ui/dropdown-menu';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

import type {
  DocumentoNEListItem,
  DocumentoNEFilters,
  EstadoDIAN,
  TipoDocumentoNE,
} from '../../types/nominaElectronica.types';
import { ESTADOS_DIAN, TIPOS_DOCUMENTO_NE, getEstadoDIANVariant } from '../../types/nominaElectronica.types';
import { formatISODate } from '@/utils/dateUtils';

interface DocumentosNETableProps {
  documentos: DocumentoNEListItem[];
  loading: boolean;
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
  filters: DocumentoNEFilters;
  onCambiarPagina: (page: number) => void;
  onCambiarFiltros: (filters: DocumentoNEFilters) => void;
  onEnviar: (documentoId: number) => Promise<void>;
  onDescargarXML: (documentoId: number, nombre: string) => Promise<void>;
  onConsultarEstado: (documentoId: number) => Promise<void>;
  onVerDetalle: (documentoId: number) => void;
  onGenerarNotaAjuste?: (documento: DocumentoNEListItem) => void;
  enviando?: boolean;
}

export function DocumentosNETable({
  documentos,
  loading,
  pagination,
  filters,
  onCambiarPagina,
  onCambiarFiltros,
  onEnviar,
  onDescargarXML,
  onConsultarEstado,
  onVerDetalle,
  onGenerarNotaAjuste,
  enviando,
}: DocumentosNETableProps) {
  const [search, setSearch] = useState(filters.search || '');
  const [documentoEnviando, setDocumentoEnviando] = useState<number | null>(null);

  const handleSearchKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      onCambiarFiltros({ ...filters, search });
    }
  };

  const handleEstadoChange = (value: string) => {
    const estado = value === 'todos' ? undefined : (value as EstadoDIAN);
    onCambiarFiltros({ ...filters, estado_dian: estado });
  };

  const handleTipoDocChange = (value: string) => {
    const tipo = value === 'todos' ? undefined : (value as TipoDocumentoNE);
    onCambiarFiltros({ ...filters, tipo_documento: tipo });
  };

  const handleEnviar = async (doc: DocumentoNEListItem) => {
    setDocumentoEnviando(doc.id);
    try {
      await onEnviar(doc.id);
    } finally {
      setDocumentoEnviando(null);
    }
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(value);
  };

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return '-';
    return formatISODate(dateStr, {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    });
  };

  const getEstadoIcon = (estado: EstadoDIAN) => {
    switch (estado) {
      case 'aceptado':
        return <CheckCircle2 className="h-4 w-4 text-nomin-ne-stat-green-text" />;
      case 'rechazado':
      case 'error':
        return <XCircle className="h-4 w-4 text-nomin-ne-stat-red-text" />;
      case 'enviado':
      case 'procesando':
        return <Loader2 className="h-4 w-4 text-nomin-ne-stat-yellow-text animate-spin" />;
      default:
        return <Clock className="h-4 w-4 text-nomin-ne-stat-gray-text opacity-70" />;
    }
  };

  const puedeEnviar = (estado: EstadoDIAN) => {
    return estado === 'generado' || estado === 'error';
  };

  const puedeGenerarNota = (doc: DocumentoNEListItem) => {
    return doc.estado_dian === 'aceptado' && doc.tipo_documento === 'NOM';
  };

  return (
    <div className="space-y-4">
      {/* Filtros */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <Input
            placeholder="Buscar por número, CUNE o empleado..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={handleSearchKeyDown}
            className="max-w-sm"
          />
        </div>

        <Select
          value={filters.tipo_documento || 'todos'}
          onValueChange={handleTipoDocChange}
        >
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Tipo documento" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todos">Todos los tipos</SelectItem>
            {TIPOS_DOCUMENTO_NE.map((tipo) => (
              <SelectItem key={tipo.value} value={tipo.value}>
                {tipo.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select
          value={filters.estado_dian || 'todos'}
          onValueChange={handleEstadoChange}
        >
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Estado DIAN" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todos">Todos los estados</SelectItem>
            {ESTADOS_DIAN.map((estado) => (
              <SelectItem key={estado.value} value={estado.value}>
                {estado.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Tabla */}
      <div className="border rounded-lg overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Documento</TableHead>
              <TableHead>Empleado</TableHead>
              <TableHead>Periodo</TableHead>
              <TableHead className="text-right">Total</TableHead>
              <TableHead>Estado</TableHead>
              <TableHead>Fecha</TableHead>
              <TableHead className="text-right">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin mx-auto text-nomin-ne-accent" />
                  <p className="mt-2 text-sm text-muted-foreground">Cargando documentos...</p>
                </TableCell>
              </TableRow>
            ) : documentos.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8">
                  <FileText className="h-12 w-12 mx-auto text-muted-foreground/30" />
                  <p className="mt-2 text-muted-foreground">No hay documentos</p>
                </TableCell>
              </TableRow>
            ) : (
              documentos.map((doc) => (
                <TableRow key={doc.id}>
                  <TableCell>
                    <div className="flex flex-col">
                      <span className="font-medium">{doc.numero_completo}</span>
                      <span className="text-xs text-muted-foreground">
                        {doc.tipo_documento_display}
                      </span>
                    </div>
                  </TableCell>

                  <TableCell>
                    <div className="flex flex-col">
                      <span className="text-sm">{doc.empleado_nombre}</span>
                      <span className="text-xs text-muted-foreground">
                        {doc.empleado_codigo}
                      </span>
                    </div>
                  </TableCell>

                  <TableCell>
                    <span className="text-sm">{doc.periodo_codigo}</span>
                  </TableCell>

                  <TableCell className="text-right">
                    <span className="font-medium">{formatCurrency(doc.total_pagar)}</span>
                  </TableCell>

                  <TableCell>
                    <TooltipProvider>
                      <Tooltip>
                        <TooltipTrigger>
                          <Badge variant={getEstadoDIANVariant(doc.estado_dian)}>
                            <span className="flex items-center gap-1">
                              {getEstadoIcon(doc.estado_dian)}
                              {doc.estado_dian_display}
                            </span>
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>
                          {doc.cune ? (
                            <p className="text-xs">CUNE: {doc.cune.slice(0, 20)}...</p>
                          ) : (
                            <p className="text-xs">Sin CUNE generado</p>
                          )}
                          {doc.intentos_envio > 0 && (
                            <p className="text-xs">Intentos: {doc.intentos_envio}</p>
                          )}
                        </TooltipContent>
                      </Tooltip>
                    </TooltipProvider>
                  </TableCell>

                  <TableCell>
                    <span className="text-sm">{formatDate(doc.fecha_generacion)}</span>
                  </TableCell>

                  <TableCell className="text-right">
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="sm">
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => onVerDetalle(doc.id)}>
                          <Eye className="h-4 w-4 mr-2" />
                          Ver detalle
                        </DropdownMenuItem>

                        {doc.cune && (
                          <DropdownMenuItem
                            onClick={() => onDescargarXML(doc.id, doc.numero_completo)}
                          >
                            <Download className="h-4 w-4 mr-2" />
                            Descargar XML
                          </DropdownMenuItem>
                        )}

                        <DropdownMenuSeparator />

                        {puedeEnviar(doc.estado_dian) && (
                          <DropdownMenuItem
                            onClick={() => handleEnviar(doc)}
                            disabled={enviando || documentoEnviando === doc.id}
                          >
                            {documentoEnviando === doc.id ? (
                              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                            ) : (
                              <Send className="h-4 w-4 mr-2" />
                            )}
                            Enviar a DIAN
                          </DropdownMenuItem>
                        )}

                        {(doc.estado_dian === 'enviado' || doc.estado_dian === 'procesando') && (
                          <DropdownMenuItem onClick={() => onConsultarEstado(doc.id)}>
                            <RefreshCw className="h-4 w-4 mr-2" />
                            Consultar estado
                          </DropdownMenuItem>
                        )}

                        {puedeGenerarNota(doc) && onGenerarNotaAjuste && (
                          <>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem onClick={() => onGenerarNotaAjuste(doc)}>
                              <FileEdit className="h-4 w-4 mr-2" />
                              Generar Nota de Ajuste
                            </DropdownMenuItem>
                          </>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Paginación */}
      {pagination.total_pages > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Mostrando {(pagination.page - 1) * pagination.page_size + 1} -{' '}
            {Math.min(pagination.page * pagination.page_size, pagination.total)} de{' '}
            {pagination.total} documentos
          </p>

          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => onCambiarPagina(pagination.page - 1)}
              disabled={!pagination.has_prev}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>

            <span className="flex items-center px-3 text-sm">
              Página {pagination.page} de {pagination.total_pages}
            </span>

            <Button
              variant="outline"
              size="sm"
              onClick={() => onCambiarPagina(pagination.page + 1)}
              disabled={!pagination.has_next}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

export default DocumentosNETable;
