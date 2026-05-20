/**
 * Hooks para Entidades de Seguridad Social
 * Caché de 30 minutos (datos estáticos que cambian raramente)
 *
 * Uso en VincularEmpleadoModal:
 *   const { data: epsOpts } = useEPS();
 *   const { data: cajasOpts } = useCajasCompensacion('52'); // Nariño
 */
import { useQuery } from '@tanstack/react-query';
import { entidadesSeguridadSocialService } from '../services/entidadesSeguridadSocialService';

/** Cache de datos de entidades (30 min) - son tablas maestras que cambian poco */
const STALE_TIME = 1000 * 60 * 30;

// ── EPS ──────────────────────────────────────────────────────────────────────

interface UseEPSOptions {
  /** Filtrar por régimen ('CONTRIBUTIVO' | 'SUBSIDIADO') */
  regimen?: 'CONTRIBUTIVO' | 'SUBSIDIADO';
  /** Filtrar por cobertura en departamento (código DANE) */
  departamento?: string;
  /** Desactivar la query */
  enabled?: boolean;
}

export function useEPS(options: UseEPSOptions = {}) {
  const { regimen, departamento, enabled = true } = options;

  return useQuery({
    queryKey: ['nomina', 'catalogos', 'eps', { regimen, departamento }],
    queryFn: () => {
      if (regimen) return entidadesSeguridadSocialService.getEPSPorRegimen(regimen);
      if (departamento) return entidadesSeguridadSocialService.getEPSPorDepartamento(departamento);
      return entidadesSeguridadSocialService.getEPS();
    },
    staleTime: STALE_TIME,
    enabled,
  });
}

// ── AFP ──────────────────────────────────────────────────────────────────────

export function useAFP(options: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: ['nomina', 'catalogos', 'afp'],
    queryFn: entidadesSeguridadSocialService.getAFP,
    staleTime: STALE_TIME,
    enabled: options.enabled ?? true,
  });
}

// ── Fondos de Cesantías ──────────────────────────────────────────────────────

export function useFondosCesantias(options: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: ['nomina', 'catalogos', 'fondos-cesantias'],
    queryFn: entidadesSeguridadSocialService.getFondosCesantias,
    staleTime: STALE_TIME,
    enabled: options.enabled ?? true,
  });
}

// ── Cajas de Compensación ────────────────────────────────────────────────────

/**
 * @param codigoDane Código DANE del departamento (ej: '52' = Nariño)
 *   Si no se provee, retorna todas las cajas activas.
 *   Para empresas en Nariño: Comfamiliar Nariño (CCF52) aparecerá primero.
 */
export function useCajasCompensacion(codigoDane?: string, options: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: ['nomina', 'catalogos', 'cajas-compensacion', codigoDane ?? 'all'],
    queryFn: () =>
      codigoDane
        ? entidadesSeguridadSocialService.getCajasCompensacionPorDepartamento(codigoDane)
        : entidadesSeguridadSocialService.getCajasCompensacion(),
    staleTime: STALE_TIME,
    enabled: options.enabled ?? true,
  });
}

// ── ARL ──────────────────────────────────────────────────────────────────────

export function useARL(options: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: ['nomina', 'catalogos', 'arl'],
    queryFn: entidadesSeguridadSocialService.getARL,
    staleTime: STALE_TIME,
    enabled: options.enabled ?? true,
  });
}

// ── Hook combinado (todos los catálogos) ─────────────────────────────────────

/**
 * Carga todos los catálogos de seguridad social en paralelo.
 * Útil para pre-cargar en la página de gestión de empleados.
 *
 * @param codigoDane Código DANE del departamento empresa (filtra cajas)
 */
export function useCatalogosSeguridad(codigoDane?: string) {
  const eps = useEPS();
  const afp = useAFP();
  const fondosCesantias = useFondosCesantias();
  const cajas = useCajasCompensacion(codigoDane);
  const arl = useARL();

  const isLoading = eps.isLoading || afp.isLoading || fondosCesantias.isLoading
    || cajas.isLoading || arl.isLoading;

  const isError = eps.isError || afp.isError || fondosCesantias.isError
    || cajas.isError || arl.isError;

  return {
    eps: eps.data ?? [],
    afp: afp.data ?? [],
    fondosCesantias: fondosCesantias.data ?? [],
    cajas: cajas.data ?? [],
    arl: arl.data ?? [],
    isLoading,
    isError,
  };
}
