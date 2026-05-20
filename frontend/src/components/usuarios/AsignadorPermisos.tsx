/**
 * Component: AsignadorPermisos
 * Sistema GESPRECON - Frontend
 * 
 * Componente para asignar permisos a usuarios
 * Muestra checkboxes agrupados por módulo
 */

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion'
import {
  Shield,
  CheckCircle2,
  Circle,
  AlertCircle
} from 'lucide-react'
import type { PermisosMap, ModuloSistema, Permiso } from '@/types/permisos.types'

// ============================================================================
// TYPES
// ============================================================================

interface AsignadorPermisosProps {
  permisosDisponibles: PermisosMap
  permisosAsignados: string[]  // Array de códigos
  onChange: (permisos: string[]) => void
  modoLectura?: boolean
  usuarioEsAdmin?: boolean
}

// ============================================================================
// HELPERS
// ============================================================================

const ICONOS_MODULOS: Record<ModuloSistema, React.ReactNode> = {
  VIGENCIAS: '📅',
  PRESUPUESTO: '💰',
  CONTABLE: '📊',
  COMERCIAL: '🏪',
  CONTRATACION: '📄',
}

const COLORES_MODULOS: Record<ModuloSistema, string> = {
  VIGENCIAS: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
  PRESUPUESTO: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
  CONTABLE: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200',
  COMERCIAL: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
  CONTRATACION: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200',
}

// ============================================================================
// COMPONENT
// ============================================================================

export const AsignadorPermisos: React.FC<AsignadorPermisosProps> = ({
  permisosDisponibles,
  permisosAsignados,
  onChange,
  modoLectura = false,
  usuarioEsAdmin = false
}) => {
  const [permisosSeleccionados, setPermisosSeleccionados] = useState<Set<string>>(
    new Set(permisosAsignados)
  )

  // Sincronizar con props
  useEffect(() => {
    setPermisosSeleccionados(new Set(permisosAsignados))
  }, [permisosAsignados])

  // Manejar cambio en checkbox individual
  const handleTogglePermiso = (codigoPermiso: string) => {
    if (modoLectura || usuarioEsAdmin) return

    const nuevosPermisos = new Set(permisosSeleccionados)
    if (nuevosPermisos.has(codigoPermiso)) {
      nuevosPermisos.delete(codigoPermiso)
    } else {
      nuevosPermisos.add(codigoPermiso)
    }

    setPermisosSeleccionados(nuevosPermisos)
    onChange(Array.from(nuevosPermisos))
  }

  // Seleccionar/deseleccionar todos los permisos de un módulo
  const handleToggleModulo = (modulo: ModuloSistema, seleccionar: boolean) => {
    if (modoLectura || usuarioEsAdmin) return

    const permisosModulo = permisosDisponibles[modulo] || []
    const nuevosPermisos = new Set(permisosSeleccionados)

    permisosModulo.forEach((permiso) => {
      if (seleccionar) {
        nuevosPermisos.add(permiso.codigo)
      } else {
        nuevosPermisos.delete(permiso.codigo)
      }
    })

    setPermisosSeleccionados(nuevosPermisos)
    onChange(Array.from(nuevosPermisos))
  }

  // Verificar si todos los permisos de un módulo están seleccionados
  const todosPermisosModuloSeleccionados = (modulo: ModuloSistema): boolean => {
    const permisosModulo = permisosDisponibles[modulo] || []
    return permisosModulo.every((p) => permisosSeleccionados.has(p.codigo))
  }

  // Contar permisos seleccionados por módulo
  const contarPermisosModulo = (modulo: ModuloSistema): number => {
    const permisosModulo = permisosDisponibles[modulo] || []
    return permisosModulo.filter((p) => permisosSeleccionados.has(p.codigo)).length
  }

  if (usuarioEsAdmin) {
    return (
      <Alert className="bg-blue-50 border-blue-200 dark:bg-blue-950/20">
        <Shield className="h-4 w-4 text-blue-600" />
        <AlertDescription className="text-blue-800 dark:text-blue-200">
          Este usuario es <strong>Administrador General</strong> y tiene acceso total a todos los módulos.
          No es necesario asignar permisos individuales.
        </AlertDescription>
      </Alert>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Shield className="h-5 w-5" />
          Permisos del Usuario
        </CardTitle>
        <CardDescription>
          {modoLectura
            ? 'Permisos asignados actualmente'
            : 'Selecciona los módulos y permisos a los que tendrá acceso'}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {/* Contador de permisos */}
        <div className="mb-4 p-3 bg-muted rounded-lg">
          <div className="flex items-center justify-between">
            <span className="text-sm text-muted-foreground">
              Permisos seleccionados:
            </span>
            <Badge variant="secondary" className="text-base">
              {permisosSeleccionados.size} / {Object.values(permisosDisponibles).flat().length}
            </Badge>
          </div>
        </div>

        {/* Acordeón de módulos */}
        <Accordion type="multiple" className="w-full">
          {Object.entries(permisosDisponibles).map(([modulo, permisos]) => {
            const moduloKey = modulo as ModuloSistema
            const todosSeleccionados = todosPermisosModuloSeleccionados(moduloKey)
            const cantidadSeleccionados = contarPermisosModulo(moduloKey)
            const totalPermisos = permisos.length

            return (
              <AccordionItem key={modulo} value={modulo}>
                <AccordionTrigger className="hover:no-underline">
                  <div className="flex items-center justify-between w-full mr-4">
                    <div className="flex items-center gap-3">
                      <span className="text-2xl">{ICONOS_MODULOS[moduloKey]}</span>
                      <div className="text-left">
                        <div className="font-medium">{modulo}</div>
                        <div className="text-xs text-muted-foreground">
                          {totalPermisos} permisos disponibles
                        </div>
                      </div>
                    </div>
                    <Badge 
                      className={cantidadSeleccionados > 0 ? COLORES_MODULOS[moduloKey] : ''}
                      variant={cantidadSeleccionados > 0 ? 'default' : 'outline'}
                    >
                      {cantidadSeleccionados} / {totalPermisos}
                    </Badge>
                  </div>
                </AccordionTrigger>

                <AccordionContent>
                  <div className="space-y-4 pt-2">
                    {/* Botón seleccionar/deseleccionar todo el módulo */}
                    {!modoLectura && (
                      <div className="flex items-center gap-2 pb-2 border-b">
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => handleToggleModulo(moduloKey, !todosSeleccionados)}
                          className="h-8"
                        >
                          {todosSeleccionados ? (
                            <>
                              <Circle className="h-4 w-4 mr-2" />
                              Deseleccionar todos
                            </>
                          ) : (
                            <>
                              <CheckCircle2 className="h-4 w-4 mr-2" />
                              Seleccionar todos
                            </>
                          )}
                        </Button>
                      </div>
                    )}

                    {/* Lista de permisos */}
                    <div className="space-y-3">
                      {permisos.map((permiso: Permiso) => {
                        const estaSeleccionado = permisosSeleccionados.has(permiso.codigo)

                        return (
                          <div
                            key={permiso.codigo}
                            className={`
                              flex items-start gap-3 p-3 rounded-lg border
                              ${estaSeleccionado ? 'bg-primary/5 border-primary/20' : 'bg-background'}
                              ${!modoLectura && 'hover:bg-muted/50 cursor-pointer'}
                            `}
                            onClick={() => !modoLectura && handleTogglePermiso(permiso.codigo)}
                          >
                            <Checkbox
                              id={permiso.codigo}
                              checked={estaSeleccionado}
                              onCheckedChange={() => handleTogglePermiso(permiso.codigo)}
                              disabled={modoLectura}
                              className="mt-1"
                            />
                            <div className="flex-1 space-y-1">
                              <Label
                                htmlFor={permiso.codigo}
                                className={`text-sm font-medium leading-none ${!modoLectura && 'cursor-pointer'}`}
                              >
                                {permiso.nombre}
                              </Label>
                              <p className="text-xs text-muted-foreground">
                                {permiso.descripcion}
                              </p>
                              <code className="text-xs bg-muted px-2 py-0.5 rounded">
                                {permiso.codigo}
                              </code>
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                </AccordionContent>
              </AccordionItem>
            )
          })}
        </Accordion>

        {/* Mensaje si no hay permisos seleccionados */}
        {permisosSeleccionados.size === 0 && !modoLectura && (
          <Alert variant="destructive" className="mt-4">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Debes seleccionar al menos un permiso para que el usuario pueda acceder al sistema.
            </AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  )
}
