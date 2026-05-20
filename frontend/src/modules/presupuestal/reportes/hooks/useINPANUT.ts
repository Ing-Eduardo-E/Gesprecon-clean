/**
 * Hook para obtener reporte INPANUT (Indicador de PAC No Utilizado)
 */
import { useQuery } from '@tanstack/react-query'
import { inpanutService } from '../services/inpanut.service'

export const inpanutQueryKeys = {
  all: ['inpanut'] as const,
  reporte: (mes: number, vigencia: number) =>
    [...inpanutQueryKeys.all, 'reporte', mes, vigencia] as const,
}

export function useReporteINPANUT(mes: number, vigencia: number) {
  return useQuery({
    queryKey: inpanutQueryKeys.reporte(mes, vigencia),
    queryFn: () => inpanutService.obtenerReporte(mes, vigencia),
    enabled: mes >= 1 && mes <= 12 && vigencia > 0,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}
