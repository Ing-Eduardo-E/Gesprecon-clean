/**
 * Hook personalizado para gestión de cronograma de pagos
 * Incluye funcionalidad para editar fechas y propagar cambios
 */
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import api from '@/services/api';
import { obligacionesKeys } from '../../hooks/useObligaciones';
import { logger } from '@/utils/logger'

export interface ActualizarFechaCronograma {
  cronograma_cuota_id: number;
  nueva_fecha_pago: string;
  motivo_cambio?: string;
}

export interface ResultadoActualizacionFecha {
  cronograma_actualizado: {
    id: number;
    fecha_pago: string;
    numero_cuota: number;
    concepto: string;
  };
  obligaciones_actualizadas: Array<{
    id: number;
    numero_op: string;
    periodo_causacion_fin: string;
    fecha_factura?: string;
  }>;
  cambios_aplicados: {
    cronograma: boolean;
    obligaciones: number;
    documentos_futuros: boolean;
  };
  mensaje: string;
}

/**
 * Hook para actualizar fecha de cronograma con propagación
 */
export function useActualizarFechaCronograma() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: ActualizarFechaCronograma): Promise<ResultadoActualizacionFecha> => {
      const response = await api.patch(
        `/presupuestal/cronograma-pagos/${data.cronograma_cuota_id}/actualizar-fecha/`,
        {
          nueva_fecha_pago: data.nueva_fecha_pago,
          motivo_cambio: data.motivo_cambio || 'Ajuste de fecha de pago'
        }
      );
      return response.data;
    },
    onSuccess: (resultado) => {
      // Invalidar queries relacionadas para refrescar datos
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.cuotasListas() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.dashboard() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
      
      // Toast de éxito con detalles
      toast.success('Fecha actualizada correctamente', {
        description: `${resultado.mensaje}. ${resultado.cambios_aplicados.obligaciones} documentos actualizados.`,
        duration: 5000,
      });
    },
    onError: (error) => {
      logger.error('Error al actualizar fecha del cronograma:', error);
      const mensaje = error instanceof Error 
        ? error.message 
        : 'Error al actualizar la fecha del cronograma';
      
      toast.error('Error al actualizar fecha', {
        description: mensaje,
        duration: 8000,
      });
    },
  });
}

/**
 * Hook para validar fecha antes de actualizar
 */
export function useValidarFechaCronograma() {
  return useMutation({
    mutationFn: async (data: { cronograma_cuota_id: number; nueva_fecha: string }) => {
      const response = await api.post(
        `/presupuestal/cronograma-pagos/${data.cronograma_cuota_id}/validar-fecha/`,
        { nueva_fecha_pago: data.nueva_fecha }
      );
      return response.data;
    },
    onError: (error) => {
      logger.error('Error al validar fecha:', error);
      const mensaje = error instanceof Error 
        ? error.message 
        : 'Error al validar la fecha';
      toast.error('Fecha inválida', {
        description: mensaje,
        duration: 5000,
      });
    },
  });
}