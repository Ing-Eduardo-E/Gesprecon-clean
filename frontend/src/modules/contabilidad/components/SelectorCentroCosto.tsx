/**
 * Selector de Centros de Costo
 */

import React, { useState, useMemo } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
    Popover,
    PopoverContent,
    PopoverTrigger,
} from '@/components/ui/popover'
import { Search, X, Layers } from 'lucide-react'
import { cn } from '@/lib/utils'
import { useCentrosCosto } from '../hooks/useCentrosCosto'
import type { CentroCosto } from '../services/centro-costo.service'

export interface SelectorCentroCostoProps {
    value?: string | CentroCosto | null
    onChange: (centro: CentroCosto | null) => void
    label?: string
    placeholder?: string
    description?: string
    required?: boolean
    className?: string
    disabled?: boolean
}

export const SelectorCentroCosto: React.FC<SelectorCentroCostoProps> = ({
    value,
    onChange,
    label,
    placeholder = 'Seleccionar centro de costo...',
    description,
    required = false,
    className = '',
    disabled = false,
}) => {
    const [open, setOpen] = useState(false)
    const [busqueda, setBusqueda] = useState('')

    const { centros, loading } = useCentrosCosto({
        search: busqueda.length >= 2 ? busqueda : undefined,
        activo: true
    })

    const centroSeleccionado = useMemo(() => {
        if (!value) return null
        if (typeof value === 'object') return value
        return centros.find(c => c.id === value || c.codigo === value) || null
    }, [value, centros])

    const seleccionarCentro = (centro: CentroCosto) => {
        onChange(centro)
        setOpen(false)
        setBusqueda('')
    }

    const limpiarSeleccion = () => {
        onChange(null)
        setBusqueda('')
    }

    return (
        <div className={cn('space-y-2', className)}>
            {label && (
                <Label className="text-sm font-medium text-gray-700">
                    {label}
                    {required && <span className="text-red-500 ml-1">*</span>}
                </Label>
            )}

            {description && (
                <p className="text-xs text-gray-500">{description}</p>
            )}

            <Popover open={open} onOpenChange={setOpen}>
                <PopoverTrigger asChild>
                    <Button
                        variant="outline"
                        role="combobox"
                        aria-expanded={open}
                        disabled={disabled}
                        className="w-full justify-between h-auto min-h-[40px] px-3 py-2 text-sm hover:bg-gray-50"
                    >
                        <div className="flex items-center gap-2 min-w-0 flex-1">
                            <Layers className="h-4 w-4 text-gray-400 flex-shrink-0" />
                            <div className="flex flex-col items-start min-w-0 flex-1">
                                {centroSeleccionado ? (
                                    <>
                                        <span className="truncate text-left font-medium">
                                            {centroSeleccionado.codigo} - {centroSeleccionado.nombre}
                                        </span>
                                    </>
                                ) : (
                                    <span className="text-gray-400">{placeholder}</span>
                                )}
                            </div>
                        </div>

                        {centroSeleccionado && !disabled && (
                            <X
                                className="h-3 w-3 text-gray-400 hover:text-red-500 cursor-pointer"
                                onClick={(e) => {
                                    e.stopPropagation()
                                    limpiarSeleccion()
                                }}
                            />
                        )}
                    </Button>
                </PopoverTrigger>

                <PopoverContent className="w-80 p-0" side="bottom" align="start">
                    <div className="p-3 border-b bg-gray-50">
                        <div className="relative">
                            <Search className="absolute left-2 top-2.5 h-4 w-4 text-gray-400" />
                            <Input
                                placeholder="Buscar centro de costo..."
                                value={busqueda}
                                onChange={(e) => setBusqueda(e.target.value)}
                                className="pl-8 text-sm"
                                autoFocus
                            />
                        </div>
                    </div>

                    <div className="max-h-[250px] overflow-y-auto p-1">
                        {loading ? (
                            <div className="flex items-center justify-center py-6">
                                <div className="w-5 h-5 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                            </div>
                        ) : centros.length === 0 ? (
                            <div className="p-6 text-center text-xs text-gray-500">
                                No se encontraron resultados
                            </div>
                        ) : (
                            centros.map((centro) => (
                                <button
                                    key={centro.id}
                                    type="button"
                                    onClick={() => seleccionarCentro(centro)}
                                    className={cn(
                                        'w-full text-left px-3 py-2 rounded-md hover:bg-gray-100 transition-colors text-sm',
                                        centroSeleccionado?.id === centro.id && 'bg-blue-50'
                                    )}
                                >
                                    <span className="font-bold mr-2">{centro.codigo}</span>
                                    <span>{centro.nombre}</span>
                                </button>
                            ))
                        )}
                    </div>
                </PopoverContent>
            </Popover>
        </div>
    )
}
