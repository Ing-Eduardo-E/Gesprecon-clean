/**
 * Selector de Deudores - Componente Reutilizable
 *
 * Para seleccionar terceros que deben dinero a la entidad (Ingresos).
 * Incluye opción de crear nuevo deudor inline.
 *
 * Ejemplo de uso:
 * ```tsx
 * import { SelectorDeudor } from '@/modules/deudores'
 *
 * <SelectorDeudor
 *   value={formData.deudor}
 *   onChange={(deudor) => setFormData({...formData, deudor})}
 *   label="Deudor"
 *   required={true}
 *   permitirCrear={true}
 * />
 * ```
 */

import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { User, Search, X, Users, Plus, Building2, Upload } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import type { DeudorSelect, TipoDeudorType } from '../types';
import { TipoDeudorLabels } from '../types';
import { useDeudoresSelect } from '../hooks';

export interface SelectorDeudorProps {
  /** Deudor seleccionado actualmente (puede ser objeto completo o solo ID) */
  value?: DeudorSelect | number | null;
  /** Callback cuando cambia la selección */
  onChange: (deudor: DeudorSelect | null) => void;
  /** Etiqueta del campo */
  label: string;
  /** Placeholder cuando no hay selección */
  placeholder?: string;
  /** Descripción adicional */
  description?: string;
  /** Si el campo es obligatorio */
  required?: boolean;
  /** Clases CSS adicionales */
  className?: string;
  /** Filtrar por tipos de deudor específicos */
  tiposDeudor?: TipoDeudorType[];
  /** Deshabilitar el selector */
  disabled?: boolean;
  /** Permitir crear nuevo deudor inline */
  permitirCrear?: boolean;
  /** Callback cuando se quiere crear un nuevo deudor */
  onCrearNuevo?: () => void;
  /** Permitir importar deudores desde Excel */
  permitirImportar?: boolean;
  /** Callback cuando se quiere importar deudores */
  onImportar?: () => void;
}

export const SelectorDeudor: React.FC<SelectorDeudorProps> = ({
  value,
  onChange,
  label,
  placeholder = 'Seleccionar deudor...',
  description,
  required = false,
  className = '',
  tiposDeudor,
  disabled = false,
  permitirCrear = false,
  onCrearNuevo,
  permitirImportar = false,
  onImportar,
}) => {
  const [open, setOpen] = useState(false);
  const [busqueda, setBusqueda] = useState('');

  // Query para buscar deudores
  const { data: deudores, isLoading } = useDeudoresSelect(
    busqueda.length >= 2 ? busqueda : undefined
  );

  // Filtrar localmente los resultados
  const deudoresFiltrados = React.useMemo(() => {
    if (!deudores) return [];

    let filtered = deudores;

    // Filtrar por búsqueda local si hay menos de 2 caracteres
    if (busqueda.length >= 2) {
      const searchLower = busqueda.toLowerCase();
      filtered = filtered.filter(
        (d) =>
          d.nombre_completo?.toLowerCase().includes(searchLower) ||
          d.numero_identificacion.toLowerCase().includes(searchLower)
      );
    }

    return filtered;
  }, [deudores, busqueda]);

  // Obtener el deudor seleccionado como objeto
  const deudorSeleccionado = React.useMemo(() => {
    if (!value) return null;
    if (typeof value === 'number') {
      return deudores?.find((d) => d.id === value) || null;
    }
    return value;
  }, [value, deudores]);

  const limpiarSeleccion = () => {
    onChange(null);
    setBusqueda('');
  };

  const seleccionarDeudor = (deudor: DeudorSelect) => {
    onChange(deudor);
    setOpen(false);
    setBusqueda('');
  };

  return (
    <div className={cn('space-y-2', className)}>
      {/* Label */}
      <Label className="text-sm font-medium text-gray-700">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </Label>

      {/* Descripción */}
      {description && <p className="text-xs text-gray-500">{description}</p>}

      {/* Selector Popover */}
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            variant="outline"
            role="combobox"
            aria-expanded={open}
            disabled={disabled}
            className="w-full justify-between h-auto min-h-[40px] px-3 py-2 text-sm hover:bg-gray-50"
          >
            <div className="flex items-center gap-2 min-w-0 flex-1">
              <Building2 className="h-4 w-4 text-gray-400 flex-shrink-0" />
              <div className="flex flex-col items-start min-w-0 flex-1">
                {deudorSeleccionado ? (
                  <>
                    <span className="truncate text-left font-medium">
                      {deudorSeleccionado.nombre_completo}
                    </span>
                    <span className="text-xs text-gray-500">
                      {deudorSeleccionado.numero_identificacion}
                    </span>
                  </>
                ) : (
                  <span className="text-gray-400">{placeholder}</span>
                )}
              </div>
            </div>

            {deudorSeleccionado && !disabled && (
              <span
                role="button"
                tabIndex={0}
                title="Limpiar selección"
                aria-label="Limpiar selección"
                className="h-6 w-6 p-0 inline-flex items-center justify-center rounded-md hover:bg-red-100 cursor-pointer"
                onClick={(e) => {
                  e.stopPropagation();
                  e.preventDefault();
                  limpiarSeleccion();
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.stopPropagation();
                    e.preventDefault();
                    limpiarSeleccion();
                  }
                }}
              >
                <X className="h-3 w-3 text-red-500" />
              </span>
            )}
          </Button>
        </PopoverTrigger>

        <PopoverContent className="w-96 p-0" side="bottom" align="start">
          {/* Barra de búsqueda */}
          <div className="p-3 border-b bg-gray-50">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-2 top-2.5 h-4 w-4 text-gray-400" />
                <Input
                  placeholder="Buscar por nombre o documento..."
                  value={busqueda}
                  onChange={(e) => setBusqueda(e.target.value)}
                  className="pl-8 text-sm"
                />
              </div>
              {permitirCrear && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="flex-shrink-0"
                  onClick={() => {
                    setOpen(false);
                    onCrearNuevo?.();
                  }}
                >
                  <Plus className="h-4 w-4 mr-1" />
                  Nuevo
                </Button>
              )}
              {permitirImportar && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="flex-shrink-0"
                  onClick={() => {
                    setOpen(false);
                    onImportar?.();
                  }}
                  title="Importar deudores desde Excel"
                >
                  <Upload className="h-4 w-4" />
                </Button>
              )}
            </div>

            {deudorSeleccionado && (
              <div className="mt-2 pt-2 border-t flex items-center justify-between">
                <div className="text-xs text-gray-600">
                  <strong>Seleccionado:</strong> {deudorSeleccionado.nombre_completo}
                </div>
                <Button
                  onClick={limpiarSeleccion}
                  variant="ghost"
                  size="sm"
                  className="h-6 text-xs px-2"
                >
                  <X className="h-3 w-3 mr-1" />
                  Limpiar
                </Button>
              </div>
            )}
          </div>

          {/* Lista de resultados */}
          <div className="max-h-[300px] overflow-y-auto">
            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="flex flex-col items-center gap-2">
                  <div className="w-8 h-8 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin" />
                  <p className="text-sm text-gray-500">Cargando...</p>
                </div>
              </div>
            ) : deudoresFiltrados.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-gray-500">
                <Users className="h-12 w-12 text-gray-300 mb-2" />
                <p className="text-sm">
                  {busqueda.length >= 2
                    ? 'No se encontraron deudores'
                    : 'Escriba para buscar'}
                </p>
                <div className="flex gap-2 mt-2">
                  {permitirCrear && busqueda.length >= 2 && (
                    <Button
                      type="button"
                      variant="link"
                      size="sm"
                      onClick={() => {
                        setOpen(false);
                        onCrearNuevo?.();
                      }}
                    >
                      <Plus className="h-4 w-4 mr-1" />
                      Crear nuevo
                    </Button>
                  )}
                  {permitirImportar && busqueda.length >= 2 && (
                    <Button
                      type="button"
                      variant="link"
                      size="sm"
                      onClick={() => {
                        setOpen(false);
                        onImportar?.();
                      }}
                    >
                      <Upload className="h-4 w-4 mr-1" />
                      Importar
                    </Button>
                  )}
                </div>
              </div>
            ) : (
              <div className="p-1">
                {deudoresFiltrados.map((deudor) => (
                  <button
                    key={deudor.id}
                    type="button"
                    onClick={() => seleccionarDeudor(deudor)}
                    className={cn(
                      'w-full text-left px-3 py-2 rounded-md hover:bg-gray-100 transition-colors',
                      deudorSeleccionado?.id === deudor.id &&
                        'bg-blue-50 hover:bg-blue-100'
                    )}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-sm truncate">
                          {deudor.nombre_completo}
                        </div>
                        <div className="text-xs text-gray-500">
                          {deudor.identificacion_completa}
                        </div>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Footer con contador */}
          {deudoresFiltrados.length > 0 && (
            <div className="p-2 border-t bg-gray-50 text-xs text-gray-500 text-center">
              {deudoresFiltrados.length}{' '}
              {deudoresFiltrados.length === 1 ? 'resultado' : 'resultados'}
            </div>
          )}
        </PopoverContent>
      </Popover>
    </div>
  );
};

export default SelectorDeudor;
