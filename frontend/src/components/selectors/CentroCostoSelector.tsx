import { useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { Skeleton } from '@/components/ui/skeleton';
import { centrosCostosService } from '@/modules/configuracion/services/centrosCostosService';
import type { CentroCostoCatalogoRaw } from '@/modules/configuracion/types/centrosCostos.types';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';

interface CentroCostoSelectorProps {
  value?: string;
  onChange: (codigo: string | undefined) => void;
  label?: string;
  placeholder?: string;
  required?: boolean;
  disabled?: boolean;
  soloServiciosPublicos?: boolean;
  className?: string;
  error?: string;
}

/** Selector de Centro de Costo segun el tipo de empresa.
 * Para entidades publicas muestra solo ADM (readonly).
 * Para EICE muestra todos los centros disponibles.
 */
export function CentroCostoSelector({
  value,
  onChange,
  label = 'Centro de Costo',
  placeholder = 'Seleccionar centro de costo',
  required = false,
  disabled = false,
  soloServiciosPublicos = false,
  className,
  error,
}: CentroCostoSelectorProps) {
  const { user } = useAuth();
  const tipoEmpresa = (user?.empresa as { tipo?: string } | undefined)?.tipo as 'PUBLICA' | 'EICE' | undefined;
  const esEICE = tipoEmpresa === 'EICE';

  const { data: centros, isLoading } = useQuery<CentroCostoCatalogoRaw[]>({
    queryKey: ['centrosCostoCatalogo', esEICE ? 'EICE' : 'PUBLICA'],
    queryFn: () =>
      soloServiciosPublicos
        ? centrosCostosService.getServiciosPublicos()
        : centrosCostosService.getCentrosPorTipoEntidad(esEICE ? 'EICE' : 'PUBLICA'),
    staleTime: 10 * 60 * 1000,
  });

  // Ref para mantener siempre la última versión de onChange sin incluirla en deps
  const onChangeRef = useRef(onChange);
  useEffect(() => { onChangeRef.current = onChange; });

  // Auto-seleccionar el único centro (ADM) para entidades públicas
  useEffect(() => {
    if (!isLoading && !esEICE && centros && centros.length === 1 && !value) {
      const adm = centros[0];
      if (adm) onChangeRef.current(adm.codigo);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoading, esEICE, centros, value]);

  if (isLoading) {
    return (
      <div className={className}>
        {label && <Label className='text-sm'>{label}{required && <span className='text-red-500 ml-1'>*</span>}</Label>}
        <Skeleton className='h-9 w-full mt-1' />
      </div>
    );
  }

  // Entidad publica: solo ADM, mostrar como campo readonly
  if (!esEICE && centros && centros.length === 1) {
    const adm = centros[0];
    return (
      <div className={className}>
        {label && <Label className='text-sm'>{label}{required && <span className='text-red-500 ml-1'>*</span>}</Label>}
        <div className='mt-1 h-9 px-3 flex items-center rounded-md border border-input bg-muted text-sm text-muted-foreground'>
          {adm?.codigo} - {adm?.nombre}
        </div>
      </div>
    );
  }

  return (
    <div className={className}>
      {label && (
        <Label className='text-sm'>
          {label}
          {required && <span className='text-red-500 ml-1'>*</span>}
        </Label>
      )}
      <Select
        value={value ?? ''}
        onValueChange={(val) => onChange(val || undefined)}
        disabled={disabled}
      >
        <SelectTrigger className='mt-1'>
          <SelectValue placeholder={placeholder} />
        </SelectTrigger>
        <SelectContent>
          {centros?.map((c) => (
            <SelectItem key={c.id} value={c.codigo}>
              <span className='flex items-center gap-2'>
                <span className='font-mono text-xs text-muted-foreground'>{c.codigo}</span>
                <span>{c.nombre}</span>
              </span>
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      {error && <p className='text-xs text-red-600 mt-1'>{error}</p>}
    </div>
  );
}

export default CentroCostoSelector;
