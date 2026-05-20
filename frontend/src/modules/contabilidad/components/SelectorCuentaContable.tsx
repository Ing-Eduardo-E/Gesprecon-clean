/**
 * Selector de Cuentas Contables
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
import { Search, X, Hash } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { usePlanCuentas } from '../hooks/usePlanCuentas'
import type { PlanCuentas } from '../types/plan-cuentas.types'

export interface SelectorCuentaContableProps {
    value?: string | PlanCuentas | null
    onChange: (cuenta: PlanCuentas | null) => void
    label?: string
    placeholder?: string
    description?: string
    required?: boolean
    className?: string
    disabled?: boolean
    soloMovimiento?: boolean
}

export const SelectorCuentaContable: React.FC<SelectorCuentaContableProps> = ({
    value,
    onChange,
    label,
    placeholder = 'Seleccionar cuenta...',
    description,
    required = false,
    className = '',
    disabled = false,
    soloMovimiento = true,
}) => {
    const [open, setOpen] = useState(false)
    const [busqueda, setBusqueda] = useState('')

    const { cuentas, loading } = usePlanCuentas({
        search: busqueda.length >= 2 ? busqueda : undefined,
        permite_movimientos: soloMovimiento ? true : undefined,
        page_size: 50
    })

    // Encontrar la cuenta seleccionada si el value es solo un string (ID o Código)
    const cuentaSeleccionada = useMemo(() => {
        if (!value) return null
        if (typeof value === 'object') return value
        return cuentas.find(c => c.id === value || c.codigo === value) || null
    }, [value, cuentas])

    const seleccionarCuenta = (cuenta: PlanCuentas) => {
        onChange(cuenta)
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
                            <Hash className="h-4 w-4 text-gray-400 flex-shrink-0" />
                            <div className="flex flex-col items-start min-w-0 flex-1">
                                {cuentaSeleccionada ? (
                                    <>
                                        <span className="truncate text-left font-medium">
                                            {cuentaSeleccionada.codigo}
                                        </span>
                                        <span className="text-xs text-gray-500 truncate w-full text-left">
                                            {cuentaSeleccionada.nombre_cuenta}
                                        </span>
                                    </>
                                ) : (
                                    <span className="text-gray-400">{placeholder}</span>
                                )}
                            </div>
                        </div>

                        {cuentaSeleccionada && !disabled && (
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

                <PopoverContent className="w-96 p-0" side="bottom" align="start">
                    <div className="p-3 border-b bg-gray-50">
                        <div className="relative">
                            <Search className="absolute left-2 top-2.5 h-4 w-4 text-gray-400" />
                            <Input
                                placeholder="Buscar por código o nombre..."
                                value={busqueda}
                                onChange={(e) => setBusqueda(e.target.value)}
                                className="pl-8 text-sm"
                                autoFocus
                            />
                        </div>
                    </div>

                    <div className="max-h-[300px] overflow-y-auto">
                        {loading ? (
                            <div className="flex items-center justify-center py-8">
                                <div className="w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                            </div>
                        ) : cuentas.length === 0 ? (
                            <div className="p-8 text-center text-sm text-gray-500">
                                {busqueda.length < 2 ? 'Escriba al menos 2 caracteres...' : 'No se encontraron cuentas'}
                            </div>
                        ) : (
                            <div className="p-1">
                                {cuentas.map((cuenta) => (
                                    <button
                                        key={cuenta.codigo}
                                        type="button"
                                        onClick={() => seleccionarCuenta(cuenta)}
                                        className={cn(
                                            'w-full text-left px-3 py-2 rounded-md hover:bg-gray-100 transition-colors',
                                            cuentaSeleccionada?.codigo === cuenta.codigo && 'bg-blue-50'
                                        )}
                                    >
                                        <div className="flex items-baseline justify-between gap-2">
                                            <div className="font-mono text-sm font-bold text-blue-700">
                                                {cuenta.codigo}
                                            </div>
                                            <Badge variant="outline" className="text-[10px] uppercase">
                                                {cuenta.naturaleza}
                                            </Badge>
                                        </div>
                                        <div className="text-xs text-gray-600 truncate mt-1">
                                            {cuenta.nombre_cuenta}
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>
                </PopoverContent>
            </Popover>
        </div>
    )
}
