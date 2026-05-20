/**
 * Validaciones con Zod para modificaciones presupuestales
 */

import { z } from 'zod'
import { TipoModificacion } from '../types/modificaciones.types'
import { validarCompatibilidad } from './validacionCompatibilidad'

const datosRubroNuevoSchema = z.object({
  codigo_rubro_nuevo: z.string().min(1, 'El código es requerido'),
  nombre_rubro_nuevo: z.string().min(3, 'El nombre debe tener al menos 3 caracteres'),
  nivel_rubro_nuevo: z.number().min(1).max(10),
  tipo_cuenta_nuevo: z.enum(['A', 'C'])
})

const rubroFormularioSchema = z.object({
  rubro_id: z.number().optional(),
  es_rubro_nuevo: z.boolean().optional(),
  datos_rubro_nuevo: datosRubroNuevoSchema.optional(),
  valor_modificacion: z.number().min(0, 'El valor debe ser positivo'),
  justificacion: z.string().min(10, 'La justificación debe tener al menos 10 caracteres')
})

export const modificacionSchema = z.object({
  // Soporte para modificaciones simples Y compuestas
  tipos_modificacion: z.array(z.nativeEnum(TipoModificacion))
    .min(1, 'Debe seleccionar al menos un tipo de modificación')
    .refine(
      (tipos) => {
        // Validar compatibilidad entre tipos seleccionados
        const validacion = validarCompatibilidad(tipos)
        return validacion.es_compatible
      },
      {
        message: 'Los tipos de modificación seleccionados no son compatibles entre sí'
      }
    ),
  tipo_modificacion: z.nativeEnum(TipoModificacion).optional(), // Backward compatibility
  es_modificacion_compuesta: z.boolean().default(false),
  vigencia_fiscal: z.number().min(2000).max(2100),
  numero_acto_administrativo: z.string().min(1, 'El número del acto administrativo es requerido'),
  tipo_acto: z.enum(['RESOLUCION', 'ACUERDO', 'DECRETO']).default('RESOLUCION'),
  fecha_expedicion: z.string().min(1, 'La fecha de expedición es requerida'),
  objeto: z.string().min(10, 'El objeto debe tener al menos 10 caracteres'),
  documento_acto: z.any().optional(),
  rubros_ingresos: z.array(rubroFormularioSchema),
  rubros_gastos: z.array(rubroFormularioSchema),
  // Campos para traslados
  rubros_contracredito: z.array(rubroFormularioSchema).optional().default([]),
  rubros_credito: z.array(rubroFormularioSchema).optional().default([]),
  // Campos para aplazamientos/desaplazamientos
  rubros_aplazamiento: z.array(rubroFormularioSchema).optional().default([])
})

export type ModificacionFormSchema = z.infer<typeof modificacionSchema>
