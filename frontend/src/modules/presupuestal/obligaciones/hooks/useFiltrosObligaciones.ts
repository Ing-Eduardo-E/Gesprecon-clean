/**
 * Hook para filtros de obligaciones
 * Extraído de ListaObligaciones.tsx para cumplir regla 400 líneas
 */
import { useState } from 'react';
import type { ObligacionPresupuestal } from '../../services/obligacionesService';

interface Filtros {
  busqueda: string;
  estado: string;
  fecha_desde: string;
  fecha_hasta: string;
}

export function useFiltrosObligaciones() {
  const [filtros, setFiltros] = useState<Filtros>({
    busqueda: '',
    estado: 'todos',
    fecha_desde: '',
    fecha_hasta: ''
  });

  const limpiarFiltros = () => {
    setFiltros({
      busqueda: '',
      estado: 'todos',
      fecha_desde: '',
      fecha_hasta: ''
    });
  };

  const aplicarFiltros = (obligaciones: ObligacionPresupuestal[]) => {
    return obligaciones.filter(obligacion => {
      // Filtro por búsqueda
      if (filtros.busqueda) {
        const termino = filtros.busqueda.toLowerCase();
        const coincide = 
          obligacion.numero_op?.toLowerCase().includes(termino) ||
          obligacion.beneficiario_nombre?.toLowerCase().includes(termino) ||
          obligacion.concepto_obligacion?.toLowerCase().includes(termino);
        
        if (!coincide) return false;
      }

      // Filtro por estado
      if (filtros.estado && filtros.estado !== 'todos' && obligacion.estado !== filtros.estado) {
        return false;
      }

      // Filtro por fecha desde
      if (filtros.fecha_desde) {
        const fechaObligacion = new Date(obligacion.created_at);
        const fechaDesde = new Date(filtros.fecha_desde);
        if (fechaObligacion < fechaDesde) return false;
      }

      // Filtro por fecha hasta
      if (filtros.fecha_hasta) {
        const fechaObligacion = new Date(obligacion.created_at);
        const fechaHasta = new Date(filtros.fecha_hasta);
        if (fechaObligacion > fechaHasta) return false;
      }

      return true;
    });
  };

  return {
    filtros,
    setFiltros,
    limpiarFiltros,
    aplicarFiltros
  };
}