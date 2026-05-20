import { useQuery } from '@tanstack/react-query';
import catalogosService from '../services/catalogosService';

interface Catalogo {
  id: number;
  nombre: string;
  codigo?: string;
}

interface CatalogosResponse {
  eps: Catalogo[];
  fondos_pension: Catalogo[];
  fondos_cesantias: Catalogo[];
  arl: Catalogo[];
  bancos: Catalogo[];
  cajas_compensacion: Catalogo[];
}

/**
 * Hook para obtener todos los catálogos necesarios para nómina
 * (EPS, AFP, ARL, Bancos, Cajas de Compensación)
 */
export const useCatalogos = () => {
  return useQuery<CatalogosResponse>({
    queryKey: ['catalogos', 'nomina'],
    queryFn: async () => {
      try {
        const [eps, fondos_pension, fondos_cesantias, arl, bancos, cajas_compensacion] = await Promise.all([
          catalogosService.eps.listar(),
          catalogosService.fondoPension.listar(),
          catalogosService.fondoCesantias.listar(),
          catalogosService.arl.listar(),
          catalogosService.banco.listar(),
          catalogosService.cajaCompensacion.listar(),
        ]);
        return { eps, fondos_pension, fondos_cesantias, arl, bancos, cajas_compensacion };
      } catch (error) {
        throw new Error('Error al cargar catálogos');
      }
    },
    staleTime: 1000 * 60 * 60, // 1 hora - los catálogos cambian muy poco
  });
};

/**
 * Hook para obtener lista de EPS
 */
export const useEPS = () => {
  return useQuery<Catalogo[]>({
    queryKey: ['catalogos', 'eps'],
    queryFn: async () => {
      const response = await fetch('/api/nomina/catalogos/eps/');
      if (!response.ok) {
        throw new Error('Error al cargar EPS');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
};

/**
 * Hook para obtener lista de AFP (Fondos de Pensiones)
 */
export const useAFP = () => {
  return useQuery<Catalogo[]>({
    queryKey: ['catalogos', 'afp'],
    queryFn: async () => {
      const response = await fetch('/api/nomina/catalogos/afp/');
      if (!response.ok) {
        throw new Error('Error al cargar AFP');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
};

/**
 * Hook para obtener lista de ARL (Riesgos Laborales)
 */
export const useARL = () => {
  return useQuery<Catalogo[]>({
    queryKey: ['catalogos', 'arl'],
    queryFn: async () => {
      const response = await fetch('/api/nomina/catalogos/arl/');
      if (!response.ok) {
        throw new Error('Error al cargar ARL');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
};

/**
 * Hook para obtener lista de Bancos colombianos
 */
export const useBancos = () => {
  return useQuery<Catalogo[]>({
    queryKey: ['catalogos', 'bancos'],
    queryFn: async () => {
      const response = await fetch('/api/nomina/catalogos/bancos/');
      if (!response.ok) {
        throw new Error('Error al cargar bancos');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
};

/**
 * Hook para obtener lista de Cajas de Compensación
 */
export const useCajas = () => {
  return useQuery<Catalogo[]>({
    queryKey: ['catalogos', 'cajas'],
    queryFn: async () => {
      const response = await fetch('/api/nomina/catalogos/cajas/');
      if (!response.ok) {
        throw new Error('Error al cargar cajas de compensación');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
};

/**
 * Hook para obtener lista de cargos
 */
export const useCargos = () => {
  return useQuery<Catalogo[]>({
    queryKey: ['catalogos', 'cargos'],
    queryFn: async () => {
      const response = await fetch('/api/nomina/cargos/');
      if (!response.ok) {
        throw new Error('Error al cargar cargos');
      }
      return response.json();
    },
    staleTime: 1000 * 60 * 30, // 30 minutos
  });
};
