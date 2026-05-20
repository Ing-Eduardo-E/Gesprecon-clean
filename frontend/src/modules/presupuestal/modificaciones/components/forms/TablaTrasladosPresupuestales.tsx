/**
 * Tabla para Traslados Presupuestales (Créditos y Contracréditos)
 * Interfaz dual: CONTRACRÉDITOS (origen/disminuye) y CRÉDITOS (destino/aumenta)
 */

import { useState, useEffect, useCallback, memo } from 'react'
import type { Control, FieldArrayWithId } from 'react-hook-form'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Plus, Minus, AlertTriangle, CheckCircle2, ArrowLeftRight } from 'lucide-react'
import type { FormularioModificacion, RubroFormulario } from '../../types/modificaciones.types'
import type { RubroPresupuestal } from '../../../shared/types/presupuestal.types'
import TablaRubrosModificacion from './TablaRubrosModificacion'

interface TablaTrasladosPresupuestalesProps {
  control: Control<FormularioModificacion>
  vigencia: number
  // Campos contracréditos (origen)
  camposContracredito: FieldArrayWithId<FormularioModificacion, 'rubros_contracredito', 'id'>[]
  agregarContracredito: (rubro: RubroFormulario) => void
  eliminarContracredito: (index: number) => void
  // Campos créditos (destino)
  camposCredito: FieldArrayWithId<FormularioModificacion, 'rubros_credito', 'id'>[]
  agregarCredito: (rubro: RubroFormulario) => void
  eliminarCredito: (index: number) => void
  // Rubros disponibles
  rubrosGastos: RubroPresupuestal[]
  // Totales
  totalContracreditos: number
  totalCreditos: number
}

/** Formateador de moneda — función pura */
const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('es-CO', { 
    style: 'currency', 
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value)
}

export default memo(function TablaTrasladosPresupuestales({
  control,
  vigencia,
  camposContracredito,
  agregarContracredito,
  eliminarContracredito,
  camposCredito,
  agregarCredito,
  eliminarCredito,
  rubrosGastos,
  totalContracreditos,
  totalCreditos
}: TablaTrasladosPresupuestalesProps) {
  
  // Calcular equilibrio
  const diferencia = Math.abs(totalContracreditos - totalCreditos)
  const estaEquilibrado = diferencia === 0 && totalContracreditos > 0 && totalCreditos > 0
  const hayDatos = totalContracreditos > 0 || totalCreditos > 0

  return (
    <div className='space-y-6'>
      {/* TABLA 1: CONTRACRÉDITOS (Rubros Origen - Disminuyen) */}
      <Card className='border-red-200 dark:border-red-800 shadow-sm bg-pres-bg-card'>
        <CardHeader className='pb-4 bg-red-50 dark:bg-red-900/20'>
          <div className='flex items-center justify-between'>
            <div className='flex items-center gap-2'>
              <Minus className='h-5 w-5 text-red-600' />
              <CardTitle className='text-base font-semibold text-red-900 dark:text-red-200'>
                Contracréditos - Rubros Origen
              </CardTitle>
              <Badge variant='outline' className='bg-red-100 dark:bg-red-900/40 text-red-800 dark:text-red-200 border-red-300 dark:border-red-700'>
                Disminuyen
              </Badge>
            </div>
            {totalContracreditos > 0 && (
              <Badge variant='secondary' className='text-sm font-semibold'>
                {formatCurrency(totalContracreditos)}
              </Badge>
            )}
          </div>
        </CardHeader>
        <CardContent className='pt-4'>
          <TablaRubrosModificacion
            control={control}
            vigencia={vigencia}
            tipoPresupuesto='GASTO'
            campos={camposContracredito}
            agregar={agregarContracredito}
            eliminar={eliminarContracredito}
            nombreCampoOverride='rubros_contracredito'
          />
        </CardContent>
      </Card>

      {/* Indicador visual de traslado */}
      {hayDatos && (
        <div className='flex justify-center'>
          <div className='flex items-center gap-2 px-4 py-2 bg-pres-bg-inset rounded-lg border dark:border-pres-border'>
            <ArrowLeftRight className='h-5 w-5 text-pres-text-secondary' />
            <span className='text-sm font-medium text-pres-text-secondary'>
              Los recursos se trasladan de origen a destino
            </span>
          </div>
        </div>
      )}

      {/* TABLA 2: CRÉDITOS (Rubros Destino - Aumentan) */}
      <Card className='border-green-200 dark:border-green-800 shadow-sm bg-pres-bg-card'>
        <CardHeader className='pb-4 bg-green-50 dark:bg-green-900/20'>
          <div className='flex items-center justify-between'>
            <div className='flex items-center gap-2'>
              <Plus className='h-5 w-5 text-green-600' />
              <CardTitle className='text-base font-semibold text-green-900 dark:text-green-200'>
                Créditos - Rubros Destino
              </CardTitle>
              <Badge variant='outline' className='bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-200 border-green-300 dark:border-green-700'>
                Aumentan
              </Badge>
            </div>
            {totalCreditos > 0 && (
              <Badge variant='secondary' className='text-sm font-semibold'>
                {formatCurrency(totalCreditos)}
              </Badge>
            )}
          </div>
        </CardHeader>
        <CardContent className='pt-4'>
          <TablaRubrosModificacion
            control={control}
            vigencia={vigencia}
            tipoPresupuesto='GASTO'
            campos={camposCredito}
            agregar={agregarCredito}
            eliminar={eliminarCredito}
            nombreCampoOverride='rubros_credito'
          />
        </CardContent>
      </Card>

      {/* VALIDACIÓN DE EQUILIBRIO */}
      {hayDatos && (
        <Card className={`shadow-sm ${estaEquilibrado ? 'border-green-300 dark:border-green-800 bg-green-50 dark:bg-green-900/20' : 'border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-900/20'}`}>
          <CardContent className='pt-6'>
            <div className='space-y-3'>
              <div className='flex items-start gap-3'>
                {estaEquilibrado ? (
                  <CheckCircle2 className='h-5 w-5 text-green-600 mt-0.5' />
                ) : (
                  <AlertTriangle className='h-5 w-5 text-amber-600 mt-0.5' />
                )}
                <div className='flex-1'>
                  <h4 className={`text-sm font-semibold ${estaEquilibrado ? 'text-green-900 dark:text-green-200' : 'text-amber-900 dark:text-amber-200'}`}>
                    {estaEquilibrado ? 'Traslado Equilibrado' : 'Traslado NO Equilibrado'}
                  </h4>
                  <p className={`text-sm mt-1 ${estaEquilibrado ? 'text-green-700 dark:text-green-300' : 'text-amber-700 dark:text-amber-300'}`}>
                    {estaEquilibrado 
                      ? 'Los montos de contracréditos y créditos están equilibrados. Puede continuar.'
                      : 'Los montos de contracréditos y créditos deben ser iguales para poder guardar.'
                    }
                  </p>
                </div>
              </div>

              <div className='grid grid-cols-3 gap-4 mt-4 pt-4 border-t border-pres-border'>
                <div className='space-y-1'>
                  <p className='text-xs font-medium text-pres-text-secondary'>Total Contracréditos</p>
                  <p className='text-lg font-bold text-red-600 dark:text-red-400'>{formatCurrency(totalContracreditos)}</p>
                </div>
                <div className='space-y-1'>
                  <p className='text-xs font-medium text-pres-text-secondary'>Total Créditos</p>
                  <p className='text-lg font-bold text-green-600 dark:text-green-400'>{formatCurrency(totalCreditos)}</p>
                </div>
                <div className='space-y-1'>
                  <p className='text-xs font-medium text-pres-text-secondary'>Diferencia</p>
                  <p className={`text-lg font-bold ${diferencia === 0 ? 'text-green-600 dark:text-green-400' : 'text-amber-600 dark:text-amber-400'}`}>
                    {formatCurrency(diferencia)}
                  </p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
})
