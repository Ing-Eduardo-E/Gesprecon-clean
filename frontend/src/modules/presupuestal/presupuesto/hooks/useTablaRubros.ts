/**
 * Hook para manejo de estado de TablaRubros
 * Migrado a TanStack Query - removed loadedRef hack
 * IMPORTANTE: Preserva lógica crítica de cálculos jerárquicos según README_TABLAS_CRITICAS.md
 */

import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import type { RubroPresupuestal } from '../../shared/types/presupuestal.types'
import { useAuth } from '@/modules/autenticacion'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { rubrosService } from '../services/rubrosService'
import { calcularTotalesJerarquicos, type RubroConTotales } from '../../shared/utils/calculosJerarquicos'

type ModoVista = 'tabla' | 'importar'

export const tablaRubrosQueryKeys = {
  all: ['presupuestal', 'tabla-rubros'] as const,
  list: (tipo: TipoPresupuesto, vigencia: number) => [...tablaRubrosQueryKeys.all, tipo, vigencia] as const,
}

// FUNCION CRITICA: Ordenar rubros jerárquicamente - NO MODIFICAR sin testing
const ordenarRubrosJerarquicamente = (rubros: RubroPresupuestal[]): RubroPresupuestal[] => {
  return rubros.sort((a, b) => {
    const codigoA = a.codigo_completo || a.id
    const codigoB = b.codigo_completo || b.id

    const partesA = codigoA.split('.').map((p: string) => parseInt(p) || 0)
    const partesB = codigoB.split('.').map((p: string) => parseInt(p) || 0)

    const maxLength = Math.max(partesA.length, partesB.length)
    for (let i = 0; i < maxLength; i++) {
      const parteA = partesA[i] || 0
      const parteB = partesB[i] || 0
      if (parteA !== parteB) {
        return parteA - parteB
      }
    }
    return 0
  })
}

export const useTablaRubros = (tipoPresupuesto: TipoPresupuesto) => {
  const { user } = useAuth()
  const { vigenciaActual } = useVigenciaContext()
  const queryClient = useQueryClient()

  const [modoVista, setModoVista] = useState<ModoVista>('tabla')
  const [rubroParaEditar, setRubroParaEditar] = useState<RubroConTotales | null>(null)
  const [codigoPadre, setCodigoPadre] = useState<string>('')
  const [mostrarFormulario, setMostrarFormulario] = useState(false)
  const [insertarDespuesDe, setInsertarDespuesDe] = useState<number>(-1)

  const empresaInfo = {
    tipo: user?.empresa?.tipo === 'EICE' ? 'EICE' : 'CCPET',
    tipoEntidad: user?.empresa?.tipo || 'PUBLICA'
  }

  const vigencia = vigenciaActual?.anio || 2025

  // FUNCION CRITICA: Cargar rubros con cálculos jerárquicos
  const rubrosQuery = useQuery({
    queryKey: tablaRubrosQueryKeys.list(tipoPresupuesto, vigencia),
    queryFn: async () => {
      const rubrosData = await rubrosService.obtenerRubros(tipoPresupuesto, vigencia)
      const rubrosOrdenados = ordenarRubrosJerarquicamente(rubrosData)
      const rubrosParaCalculo = rubrosOrdenados.map(rubro => ({
        ...rubro,
        codigo: rubro.codigo_completo
      }))
      return calcularTotalesJerarquicos(rubrosParaCalculo)
    },
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const cargarRubros = () => {
    queryClient.invalidateQueries({ queryKey: tablaRubrosQueryKeys.list(tipoPresupuesto, vigencia) })
  }

  const iniciarEdicion = (rubro: RubroConTotales) => {
    setRubroParaEditar(rubro)
    setMostrarFormulario(true)
  }

  const iniciarCreacion = (codigo = '', despuesDe = -1) => {
    setCodigoPadre(codigo)
    setInsertarDespuesDe(despuesDe)
    setRubroParaEditar(null)
    setMostrarFormulario(true)
  }

  const cancelarFormulario = () => {
    setMostrarFormulario(false)
    setRubroParaEditar(null)
    setCodigoPadre('')
    setInsertarDespuesDe(-1)
  }

  const actualizarDespuesDeOperacion = async () => {
    await queryClient.invalidateQueries({ queryKey: tablaRubrosQueryKeys.list(tipoPresupuesto, vigencia) })
    cancelarFormulario()
  }

  return {
    // Estado
    rubros: rubrosQuery.data ?? [],
    cargandoRubros: rubrosQuery.isLoading,
    modoVista,
    rubroParaEditar,
    codigoPadre,
    mostrarFormulario,
    insertarDespuesDe,
    empresaInfo,

    // Setters
    setModoVista,
    setInsertarDespuesDe,

    // Acciones
    cargarRubros,
    iniciarEdicion,
    iniciarCreacion,
    cancelarFormulario,
    actualizarDespuesDeOperacion,

    // Funciones críticas (expuestas para testing)
    ordenarRubrosJerarquicamente
  }
}
