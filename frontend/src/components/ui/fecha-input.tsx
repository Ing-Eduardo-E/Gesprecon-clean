/**
 * Componente de input de fecha con formato colombiano
 * Maneja automáticamente la conversión entre formato ISO (yyyy-MM-dd) y formato colombiano (dd-MM-yyyy)
 */

import React, { useState, useEffect } from 'react'
import { CalendarIcon } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { Calendar } from '@/components/ui/calendar'
import {
  convertirAFormatoISO,
  convertirDeFormatoISO,
  validarFormatoFechaColombiana
} from '@/utils/fechas.utils'

interface FechaInputProps {
  id?: string
  label?: string
  value?: string // En formato ISO (yyyy-MM-dd)
  onChange?: (fecha: string) => void // Retorna formato ISO (yyyy-MM-dd)
  className?: string
  placeholder?: string
  required?: boolean
  disabled?: boolean
  error?: string
  helperText?: string
}

export const FechaInput: React.FC<FechaInputProps> = ({
  id,
  label,
  value = '',
  onChange,
  className = '',
  placeholder = 'dd-MM-yyyy',
  required = false,
  disabled = false,
  error,
  helperText
}) => {
  const [fechaDisplay, setFechaDisplay] = useState('')
  const [isPopoverOpen, setIsPopoverOpen] = useState(false)

  // Sincronizar valor externo con display
  useEffect(() => {
    if (value) {
      setFechaDisplay(convertirDeFormatoISO(value))
    } else {
      setFechaDisplay('')
    }
  }, [value])

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const nuevaFecha = e.target.value
    setFechaDisplay(nuevaFecha)

    // Si está en formato completo dd-MM-yyyy, validar y convertir
    if (nuevaFecha.length === 10) {
      if (validarFormatoFechaColombiana(nuevaFecha)) {
        const fechaISO = convertirAFormatoISO(nuevaFecha)
        onChange?.(fechaISO)
      }
    } else if (nuevaFecha.length === 0) {
      onChange?.('')
    }
  }

  const handleFocus = () => {
    // Modo de edición activado (se podría usar estilo si es necesario)
  }

  const handleBlur = () => {
    // Si hay un valor válido, reformatear
    if (fechaDisplay && validarFormatoFechaColombiana(fechaDisplay)) {
      const fechaISO = convertirAFormatoISO(fechaDisplay)
      const fechaFormateada = convertirDeFormatoISO(fechaISO)
      setFechaDisplay(fechaFormateada)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    const char = e.key
    const currentValue = (e.target as HTMLInputElement).value

    // Permitir números, guiones y teclas de control
    if (!/[\d\-]/.test(char) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab', 'Enter'].includes(char)) {
      e.preventDefault()
      return
    }

    // Auto-agregar guiones
    if (/\d/.test(char)) {
      const newValue = currentValue + char
      if (newValue.length === 2 || newValue.length === 5) {
        setFechaDisplay(newValue + '-')
        e.preventDefault()
      }
    }
  }

  // Get date for Calendar without timezone shift issues
  const selectedDate = React.useMemo(() => {
    if (!value) return undefined;
    const parts = value.split('-');
    if (parts.length === 3) {
      return new Date(parseInt(parts[0], 10), parseInt(parts[1], 10) - 1, parseInt(parts[2], 10));
    }
    return undefined;
  }, [value]);

  return (
    <div className="space-y-1">
      {label && (
        <Label htmlFor={id} className={required ? "after:content-['*'] after:ml-0.5 after:text-red-500" : ""}>
          {label}
        </Label>
      )}

      <div className="relative">
        <Input
          id={id}
          type="text"
          value={fechaDisplay}
          onChange={handleInputChange}
          onFocus={handleFocus}
          onBlur={handleBlur}
          onKeyDown={handleKeyPress}
          placeholder={placeholder}
          className={`${className} ${error ? 'border-red-500' : ''} font-mono pr-10`}
          disabled={disabled}
          maxLength={10}
        />

        <Popover open={isPopoverOpen} onOpenChange={setIsPopoverOpen}>
          <PopoverTrigger asChild>
            <button
              type="button"
              className="absolute right-0 top-0 h-full px-3 text-gray-400 hover:text-gray-600 focus:outline-none cursor-pointer flex items-center"
              disabled={disabled}
            >
              <CalendarIcon className="h-4 w-4" />
            </button>
          </PopoverTrigger>
          <PopoverContent className="w-auto p-0" align="end">
            <Calendar
              mode="single"
              selected={selectedDate}
              onSelect={(date) => {
                if (date) {
                  const year = date.getFullYear();
                  const month = String(date.getMonth() + 1).padStart(2, '0');
                  const day = String(date.getDate()).padStart(2, '0');
                  const fechaISO = `${year}-${month}-${day}`;

                  setFechaDisplay(`${day}-${month}-${year}`);
                  onChange?.(fechaISO);
                  setIsPopoverOpen(false);
                }
              }}
              initialFocus
            />
          </PopoverContent>
        </Popover>
      </div>

      {/* Mensajes de ayuda y error */}
      {helperText && !error && (
        <div className="text-xs text-gray-500">
          {helperText}
        </div>
      )}

      {error && (
        <div className="text-xs text-red-500">
          {error}
        </div>
      )}

      {/* Información de formato */}
      <div className="text-xs text-gray-400">
        Formato: día-mes-año (ej: 15-03-2025)
      </div>
    </div>
  )
}

export default FechaInput