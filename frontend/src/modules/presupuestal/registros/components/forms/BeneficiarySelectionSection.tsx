/**
 * Sección de selección de beneficiario/contratista
 * Conectado dinámicamente con la tabla de beneficiarios de la empresa
 */

import React, { useState, useMemo, useEffect } from 'react'
import type { Control, UseFormWatch, UseFormSetValue, FieldErrors } from 'react-hook-form'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Controller } from 'react-hook-form'
import { CheckCircle, Search, Users, Loader2 } from 'lucide-react'
import type { CrearRPData } from '../../types/rp.types'
import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import { useListarBeneficiarios } from '@/modules/beneficiarios/hooks/useBeneficiarios'

interface BeneficiarySelectionSectionProps {
  control: Control<CrearRPData>
  watch: UseFormWatch<CrearRPData>
  setValue?: UseFormSetValue<CrearRPData>
  errors?: FieldErrors<CrearRPData>
  initialBeneficiario?: Beneficiario | null  // Beneficiario pre-seleccionado (para edición)
}

export const BeneficiarySelectionSection: React.FC<BeneficiarySelectionSectionProps> = ({
  control,
  watch,
  setValue,
  errors,
  initialBeneficiario = null
}) => {
  // Función helper para obtener el nombre completo
  const obtenerNombreCompletoHelper = (beneficiario: Beneficiario): string => {
    if (beneficiario?.razon_social) {
      return beneficiario.razon_social
    }
    if (beneficiario?.nombre_completo) {
      return beneficiario.nombre_completo
    }
    if (beneficiario?.id) {
      return `Beneficiario ${beneficiario.id}`
    }
    return 'Beneficiario sin nombre'
  }

  // Inicializar el campo de búsqueda con el beneficiario actual (si existe)
  const [busquedaBeneficiario, setBusquedaBeneficiario] = useState(() => {
    if (initialBeneficiario && initialBeneficiario.id) {
      const nombre = obtenerNombreCompletoHelper(initialBeneficiario)
      const documento = initialBeneficiario.numero_identificacion || initialBeneficiario.id?.toString() || ''

      if (nombre !== 'Beneficiario sin nombre' && documento) {
        return `${nombre} - ${documento}`
      }
    }
    return ''
  })
  const [mostrarResultados, setMostrarResultados] = useState(false)

  // Hook para cargar beneficiarios dinámicamente
  const {
    data: beneficiarios = [],
    isLoading: cargando
  } = useListarBeneficiarios()

  const beneficiarioSeleccionadoId = watch('beneficiario_id')

  // Establecer el ID del beneficiario inicial en el formulario (para edición)
  useEffect(() => {
    if (initialBeneficiario && setValue && !beneficiarioSeleccionadoId) {
      setValue('beneficiario_id', initialBeneficiario.id, { shouldValidate: true })
    }
  }, [initialBeneficiario, setValue, beneficiarioSeleccionadoId])

  // Función para obtener el nombre completo según el tipo de beneficiario
  const obtenerNombreCompleto = (beneficiario: Beneficiario): string => {
    // Para proveedores y entidades (personas jurídicas) usar razón social
    if (beneficiario.razon_social) {
      return beneficiario.razon_social
    }
    // Para personas naturales usar nombre_completo
    if (beneficiario.nombre_completo) {
      return beneficiario.nombre_completo
    }
    // Fallback al ID si no hay nombre
    return `Beneficiario ${beneficiario.id}`
  }

  // Encontrar el beneficiario seleccionado
  const beneficiarioSeleccionado = useMemo(() => {
    if (!beneficiarioSeleccionadoId) return null

    // Si hay un beneficiario inicial y coincide con el ID seleccionado, usarlo
    if (initialBeneficiario && initialBeneficiario.id === Number(beneficiarioSeleccionadoId)) {
      return initialBeneficiario
    }

    // Buscar en la lista de beneficiarios cargados
    return beneficiarios.find((b: Beneficiario) => b.id === Number(beneficiarioSeleccionadoId)) || null
  }, [beneficiarios, beneficiarioSeleccionadoId, initialBeneficiario])

  // Filtrar beneficiarios basado en búsqueda
  const beneficiariosFiltrados = useMemo(() => {
    if (!busquedaBeneficiario.trim()) return beneficiarios.slice(0, 20)

    const termino = busquedaBeneficiario.toLowerCase()
    return beneficiarios.filter((beneficiario: Beneficiario) => {
      const nombreCompleto = obtenerNombreCompleto(beneficiario).toLowerCase()
      return (
        nombreCompleto.includes(termino) ||
        beneficiario.nombre_completo?.toLowerCase().includes(termino) ||
        beneficiario.razon_social?.toLowerCase().includes(termino) ||
        beneficiario.numero_identificacion?.includes(termino) ||
        beneficiario.email?.toLowerCase().includes(termino) ||
        beneficiario.tipo_beneficiario?.toLowerCase().includes(termino)
      )
    })
  }, [beneficiarios, busquedaBeneficiario])

  const handleBusquedaBeneficiario = (termino: string) => {
    setBusquedaBeneficiario(termino)
    if (termino.trim().length >= 1) {
      setMostrarResultados(true)
    } else {
      setMostrarResultados(false)
    }
  }

  const seleccionarBeneficiario = (beneficiario: Beneficiario) => {
    // Usar setValue del formulario para actualizar correctamente
    if (setValue) {
      setValue('beneficiario_id', beneficiario.id, { shouldValidate: true })
    }
    // Usar el nombre completo correcto según el tipo
    const nombreCompleto = obtenerNombreCompleto(beneficiario)
    setBusquedaBeneficiario(`${nombreCompleto} - ${beneficiario.numero_identificacion}`)
    setMostrarResultados(false)
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <CheckCircle className="h-4 w-4" />
          3. Beneficiario / Contratista *
        </CardTitle>
        <p className="text-xs text-gray-600 dark:text-pres-text-secondary mt-1">
          Proveedores, Contratistas, Empleados, Pensionados, Entidades, etc.
        </p>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Búsqueda de beneficiarios */}
          <div className="relative">
            <Label htmlFor="busqueda_beneficiario">Buscar Beneficiario *</Label>
            <div className="relative mt-1">
              <Input
                id="busqueda_beneficiario"
                type="text"
                placeholder="Proveedor, empleado, contratista..."
                value={busquedaBeneficiario}
                onChange={(e) => handleBusquedaBeneficiario(e.target.value)}
                className="pl-10"
              />
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
              {cargando && (
                <Loader2 className="absolute right-3 top-2.5 h-4 w-4 animate-spin text-blue-500" />
              )}
            </div>

            {/* Resultados de búsqueda */}
            {mostrarResultados && (
              <div className="absolute z-10 w-full mt-1 bg-white dark:bg-pres-bg-card border border-gray-200 dark:border-pres-border rounded-md shadow-lg max-h-60 overflow-y-auto">
                {beneficiariosFiltrados.length > 0 ? (
                  <div className="p-2">
                    <div className="text-xs text-gray-500 dark:text-pres-text-secondary mb-2 px-2 flex items-center justify-between">
                      <span>{beneficiariosFiltrados.length} de {beneficiarios.length} registrados</span>
                      <span className="text-blue-600 dark:text-blue-400">Todos los tipos</span>
                    </div>
                    {beneficiariosFiltrados.map((beneficiario) => (
                      <div
                        key={beneficiario.id}
                        onClick={() => seleccionarBeneficiario(beneficiario)}
                        className="flex items-center justify-between p-2 hover:bg-gray-50 dark:hover:bg-pres-bg-inset cursor-pointer rounded text-sm transition-colors"
                      >
                        <div>
                          <div className="font-medium dark:text-pres-text">{obtenerNombreCompleto(beneficiario)}</div>
                          <div className="text-xs text-gray-500 dark:text-pres-text-secondary">
                            {beneficiario.numero_identificacion} • {beneficiario.tipo_beneficiario}
                          </div>
                        </div>
                        <Users className="h-4 w-4 text-gray-400 dark:text-pres-text-muted" />
                      </div>
                    ))}
                  </div>
                ) : busquedaBeneficiario.trim().length >= 2 ? (
                  <div className="p-4 text-center text-gray-500 dark:text-pres-text-secondary text-sm">
                    No se encontraron beneficiarios
                  </div>
                ) : null}
              </div>
            )}
          </div>

          <div className="flex items-center space-x-2 mt-6">
            <Controller
              name="es_nomina"
              control={control}
              render={({ field }) => (
                <Switch
                  checked={field.value}
                  onCheckedChange={field.onChange}
                />
              )}
            />
            <Label>¿Es para nómina?</Label>
          </div>
        </div>

        {/* Campo oculto para el ID del beneficiario con validación */}
        <Controller
          name="beneficiario_id"
          control={control}
          rules={{ required: "Debe seleccionar un beneficiario" }}
          render={({ field }) => (
            <input type="hidden" {...field} value={field.value || ''} />
          )}
        />

        {/* Mensaje de error si no hay beneficiario seleccionado */}
        {errors?.beneficiario_id && (
          <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 rounded-md mt-4">
            <p className="text-sm text-red-800 dark:text-red-400 flex items-center gap-2">
              ⚠️ <strong className="dark:text-red-300">Campo requerido:</strong> {errors.beneficiario_id.message}
            </p>
          </div>
        )}

        {/* Información del beneficiario seleccionado */}
        {beneficiarioSeleccionado && (
          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800/50 rounded-md mt-4">
            <p className="text-sm font-medium text-blue-800 dark:text-blue-400 mb-2">
              👤 Beneficiario Seleccionado
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <span className="font-medium dark:text-gray-300">
                  {beneficiarioSeleccionado.razon_social ? 'Razón Social:' : 'Nombre Completo:'}
                </span>
                <br />
                <span className="text-blue-700 dark:text-blue-300">{obtenerNombreCompleto(beneficiarioSeleccionado)}</span>
              </div>
              <div>
                <span className="font-medium dark:text-gray-300">Documento:</span>
                <br />
                <span className="text-blue-700 dark:text-blue-300">
                  {beneficiarioSeleccionado.tipo_identificacion} {beneficiarioSeleccionado.numero_identificacion}
                </span>
              </div>
              <div>
                <span className="font-medium dark:text-gray-300">Tipo:</span>
                <br />
                <span className="text-blue-700 dark:text-blue-300">{beneficiarioSeleccionado.tipo_beneficiario}</span>
              </div>
              {beneficiarioSeleccionado.email && (
                <div>
                  <span className="font-medium dark:text-gray-300">Email:</span>
                  <br />
                  <span className="text-blue-700 dark:text-blue-300">{beneficiarioSeleccionado.email}</span>
                </div>
              )}
            </div>
            {beneficiarioSeleccionado.direccion && (
              <div className="mt-2 pt-2 border-t border-blue-200 dark:border-blue-800/50">
                <span className="font-medium text-xs dark:text-gray-300">Dirección:</span>
                <p className="text-xs text-blue-700 dark:text-blue-300 mt-1">{beneficiarioSeleccionado.direccion}</p>
              </div>
            )}
          </div>
        )}

        {/* Estado sin seleccionar - Solo mostrar si está buscando activamente y no encontró nada */}
        {!beneficiarioSeleccionado &&
          mostrarResultados &&
          busquedaBeneficiario.trim() &&
          busquedaBeneficiario.trim().length >= 2 &&
          beneficiariosFiltrados.length === 0 && (
            <div className="p-4 bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800/50 rounded-md mt-4">
              <p className="text-sm text-amber-800 dark:text-amber-400">
                ℹ️ <strong className="dark:text-amber-300">Sin resultados:</strong> No se encontraron beneficiarios con "{busquedaBeneficiario}"
              </p>
              <p className="text-xs text-amber-600 dark:text-amber-500 mt-1">
                Pruebe con: razón social, nombre completo, documento, email o tipo (PROVEEDOR, CONTRATISTA, EMPLEADO, etc.)
              </p>
            </div>
          )}

      </CardContent>
    </Card>
  )
}

export default BeneficiarySelectionSection
