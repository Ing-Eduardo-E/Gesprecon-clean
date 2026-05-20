/**
 * Hook para gestión de RPs disponibles
 * Compatible con FormularioCrearDesdeRP y CrearOPForm
 * Migrado a TanStack Query - fixed hardcoded vigencia 2025
 */
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { UseFormSetValue, FieldValues } from 'react-hook-form'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import rpService from '@/modules/presupuestal/registros/services/rpService'
import type { RPDisponible } from '../../services/obligacionesService'

export const rpDisponiblesQueryKeys = {
  all: ['presupuestal', 'rps-disponibles'] as const,
  list: (vigencia: number) => [...rpDisponiblesQueryKeys.all, vigencia] as const,
}

async function fetchRPsDisponibles(vigencia: number): Promise<RPDisponible[]> {
  const filtros = {
    estado: 'EXPEDIDO',
    vigencia_fiscal: vigencia
  }

  // Primera llamada para obtener el total
  const primeraRespuesta = await rpService.obtenerRPs(filtros, 1, 100)
  let todosLosRPs = [...primeraRespuesta.results]

  // Si hay más de 100 RPs, cargar las páginas restantes
  if (primeraRespuesta.count > 100) {
    const totalPaginas = Math.ceil(primeraRespuesta.count / 100)
    const promesasPaginas = []

    for (let pagina = 2; pagina <= totalPaginas; pagina++) {
      promesasPaginas.push(rpService.obtenerRPs(filtros, pagina, 100))
    }

    const respuestasPaginas = await Promise.all(promesasPaginas)
    respuestasPaginas.forEach(respuesta => {
      todosLosRPs = [...todosLosRPs, ...respuesta.results]
    })
  }

  // Transformar al formato RPDisponible
  const rpsTransformados: RPDisponible[] = todosLosRPs.map((rp) => ({
    id: rp.id,
    numero_rp: rp.numero_rp,
    numero_contrato: rp.numero_contrato || '',
    beneficiario_nombre: rp.beneficiario_nombre || 'Sin beneficiario',
    beneficiario_nit: rp.beneficiario_documento || '',
    objeto_contractual: rp.objeto_contractual || rp.objeto_contrato || '',
    valor_contrato: parseFloat(rp.valor_contrato || 0),
    valor_causado: 0,
    saldo_disponible: parseFloat(rp.saldo_disponible || rp.valor_contrato || 0),
    vigencia_fiscal: rp.vigencia_fiscal,
    estado: rp.estado,
    tipo_operacion: rp.tipo_pago_contraloria || rp.tipo_pago
  }))

  // Ordenar por número de RP (descendente)
  rpsTransformados.sort((a, b) => b.numero_rp.localeCompare(a.numero_rp))

  return rpsTransformados
}

export function useRPDisponibles(setValue?: UseFormSetValue<FieldValues>) {
  const { vigenciaActual } = useVigenciaContext()
  const [rpSeleccionado, setRpSeleccionado] = useState<RPDisponible | null>(null)

  // Vigencia desde contexto — no usar año del sistema como fallback
  // Si vigenciaActual no está disponible, la query se deshabilita
  const vigencia = vigenciaActual
    ? (typeof vigenciaActual === 'object' ? vigenciaActual.anio : vigenciaActual)
    : undefined

  const query = useQuery({
    queryKey: rpDisponiblesQueryKeys.list(vigencia ?? 0),
    queryFn: () => fetchRPsDisponibles(vigencia!),
    enabled: vigencia !== undefined,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const rpsData = query.data ?? []

  const handleSeleccionarRP = (rp: RPDisponible) => {
    setRpSeleccionado(rp)

    if (setValue) {
      setValue('rp_id', rp.id)
      if (rp.objeto_contractual) {
        setValue('concepto_obligacion', rp.objeto_contractual)
      }
      if (rp.saldo_disponible > 0) {
        setValue('valor_obligacion', rp.saldo_disponible.toString())
      }
    }
  }

  return {
    rpsDisponibles: rpsData,
    rps: rpsData, // Alias para compatibilidad con CrearOPForm
    rpSeleccionado,
    cargandoRPs: query.isLoading,
    loading: query.isLoading, // Alias para compatibilidad con CrearOPForm
    handleSeleccionarRP
  }
}
