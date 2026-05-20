/**
 * Hook para validación de cuotas de cronograma
 * Extraído de FormularioCrearDesdeCronograma.tsx para cumplir regla 400 líneas
 */
import { useState, useEffect } from 'react';
import {
  usePlantillaObligacion,
  useCrearObligacionDesdeCronograma,
  type CuotaListaOP
} from '../../hooks/useObligaciones';

interface FormData {
  concepto_personalizado?: string;
}

export function useValidacionCuota(cuota: CuotaListaOP) {
  const [mostrarValidacion, setMostrarValidacion] = useState(false);

  // Obtener plantilla desde cronograma
  const { data: plantilla, isLoading: loadingPlantilla, error: errorPlantilla } =
    usePlantillaObligacion(cuota.id, !!cuota.id);

  // Mutation para crear OP
  const crearOP = useCrearObligacionDesdeCronograma();

  // Establecer datos sugeridos cuando se carga la plantilla
  useEffect(() => {
    if (plantilla) {
      setMostrarValidacion(true);
    }
  }, [plantilla]);

  const onSubmit = (data: FormData) => {
    crearOP.mutate({
      cronograma_cuota_id: cuota.id,
      ...data,
    });
  };

  return {
    plantilla,
    loadingPlantilla,
    errorPlantilla,
    mostrarValidacion,
    crearOP,
    onSubmit
  };
}