import React, { useState, useEffect } from 'react';
import { format, parse, isValid, isSameDay } from 'date-fns';
import { es } from 'date-fns/locale';
import { Calendar } from '../../../components/ui/calendar';
import { Button } from '../../../components/ui/button';
import { Input } from '../../../components/ui/input';
import { Label } from '../../../components/ui/label';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '../../../components/ui/popover';
import { CalendarIcon, AlertCircle, CheckCircle2, X } from 'lucide-react';
import { cn } from '../../../lib/utils';
import { useValidarFecha, useTodosFestivos } from '../hooks/useDiasHabiles';
import type { InfoFecha } from '../types/festivo.types';

interface FechaHabilPickerProps {
  value?: string;
  onChange: (fecha: string) => void;
  label?: string;
  error?: string;
  disabled?: boolean;
  /** Si es true, solo permite seleccionar días hábiles */
  soloHabiles?: boolean;
  /** Callback cuando se intenta seleccionar un día no hábil */
  onFechaNoHabil?: (info: InfoFecha) => void;
  className?: string;
  /** Placeholder para el input */
  placeholder?: string;
}

/**
 * Componente de selector de fecha con validación de días hábiles
 *
 * Características:
 * - Muestra visualmente festivos y fines de semana
 * - Valida que la fecha sea día hábil (opcional)
 * - Sugiere el siguiente día hábil si la fecha no es válida
 * - Soporte para input manual y selector de calendario
 *
 * @example
 * <FechaHabilPicker
 *   value="2026-03-10"
 *   onChange={setFecha}
 *   label="Fecha de expedición"
 *   soloHabiles={true}
 * />
 */
export function FechaHabilPicker({
  value,
  onChange,
  label,
  error,
  disabled = false,
  soloHabiles = true,
  onFechaNoHabil,
  className,
  placeholder = 'DD/MM/AAAA',
}: FechaHabilPickerProps) {
  const [open, setOpen] = useState(false);
  const [inputValue, setInputValue] = useState(value || '');

  // Obtener el año de la fecha seleccionada, o el año actual si no hay fecha
  const selectedDate = value ? parse(value, 'yyyy-MM-dd', new Date()) : new Date();
  const yearToLoad = selectedDate.getFullYear();

  const { data: festivosData } = useTodosFestivos(yearToLoad);
  const { data: validacionData, isLoading } = useValidarFecha(value || null, !!value);

  // Estado para el mes/año actual del calendario (permite navegación)
  const [calendarMonth, setCalendarMonth] = useState(selectedDate.getMonth());
  const [calendarYear, setCalendarYear] = useState(selectedDate.getFullYear());

  // Set de fechas festivas para el calendario
  const fechasFestivas = React.useMemo(() => {
    if (!festivosData?.festivos) return new Set<string>();
    return new Set(festivosData.festivos.map((f) => f.fecha));
  }, [festivosData]);

  // Función para determinar si una fecha está deshabilitada
  const isDateDisabled = (date: Date): boolean => {
    if (!soloHabiles) return false;

    const dayOfWeek = date.getDay();
    // Deshabilitar fines de semana
    if (dayOfWeek === 0 || dayOfWeek === 6) return true;

    // Deshabilitar festivos
    const fechaStr = format(date, 'yyyy-MM-dd');
    return fechasFestivas.has(fechaStr);
  };

  // Modificadores para el calendario
  const modifiers = {
    festivo: (date: Date) => {
      const fechaStr = format(date, 'yyyy-MM-dd');
      return fechasFestivas.has(fechaStr);
    },
    finDeSemana: (date: Date) => {
      const day = date.getDay();
      return day === 0 || day === 6;
    },
    selected: (date: Date) => {
      if (!value) return false;
      const currentSelected = parse(value, 'yyyy-MM-dd', new Date());
      return isValid(currentSelected) && isSameDay(date, currentSelected);
    },
  };

  const modifiersStyles = {
    festivo: {
      backgroundColor: '#fef2f2',
      color: '#dc2626',
      borderRadius: '6px',
      fontWeight: '500' as const,
    },
    finDeSemana: {
      backgroundColor: '#f9fafb',
      color: '#9ca3af',
    },
    selected: {
      backgroundColor: 'hsl(var(--primary))',
      color: 'white',
      borderRadius: '6px',
      fontWeight: '600' as const,
    },
  };

  const handleSelect = (date: Date | undefined) => {
    if (!date) return;

    const fechaStr = format(date, 'yyyy-MM-dd');

    if (soloHabiles && isDateDisabled(date)) {
      // Si solo permite hábiles, no hacer nada
      return;
    }

    // Actualizar el mes/año del calendario para mostrar el mes correcto
    setCalendarMonth(date.getMonth());
    setCalendarYear(date.getFullYear());

    setInputValue(format(date, 'dd/MM/yyyy'));
    onChange(fechaStr);
    setOpen(false);
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setInputValue(val);

    // Intentar parsear fecha en formato dd/mm/yyyy
    if (val.length === 10) {
      const parsed = parse(val, 'dd/MM/yyyy', new Date());
      if (isValid(parsed)) {
        const fechaStr = format(parsed, 'yyyy-MM-dd');
        // Actualizar el mes/año del calendario
        setCalendarMonth(parsed.getMonth());
        setCalendarYear(parsed.getFullYear());
        onChange(fechaStr);
      }
    }
  };

  // Efecto para sincronizar el mes/año del calendario con el valor seleccionado
  useEffect(() => {
    if (value) {
      const parsed = parse(value, 'yyyy-MM-dd', new Date());
      if (isValid(parsed)) {
        setCalendarMonth(parsed.getMonth());
        setCalendarYear(parsed.getFullYear());
      }
    }
  }, [value]);

  // Efecto para sugerir fecha hábil
  useEffect(() => {
    if (validacionData && !validacionData.es_dia_habil && onFechaNoHabil) {
      onFechaNoHabil(validacionData);
    }
  }, [validacionData, onFechaNoHabil]);

  const dateValue = value ? parse(value, 'yyyy-MM-dd', new Date()) : undefined;
  const clearDate = () => {
    setInputValue('');
    onChange('');
  };

  // Rango de años para el dropdown (10 años atrás, 5 adelante)
  const currentYear = new Date().getFullYear();
  const startMonth = new Date(currentYear - 10, 0, 1);
  const endMonth = new Date(currentYear + 5, 11, 31);

  return (
    <div className={cn('space-y-2', className)}>
      {label && <Label htmlFor="fecha-picker">{label}</Label>}

      <div className="flex gap-2">
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger asChild>
            <Button
              variant="outline"
              className={cn(
                'w-full justify-start text-left font-normal h-10',
                !value && 'text-muted-foreground',
                error && 'border-destructive ring-destructive/20 ring-[3px]'
              )}
              disabled={disabled}
            >
              <CalendarIcon className="mr-2 h-4 w-4" />
              {selectedDate && isValid(selectedDate) ? (
                format(selectedDate, 'PPP', { locale: es })
              ) : (
                <span>{placeholder}</span>
              )}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-auto min-w-[340px] p-0" align="start">
            <Calendar
              mode="single"
              captionLayout="dropdown"
              className="p-3"
              selected={selectedDate}
              onSelect={handleSelect}
              disabled={soloHabiles ? isDateDisabled : undefined}
              modifiers={modifiers}
              modifiersStyles={modifiersStyles}
              locale={es}
              month={new Date(calendarYear, calendarMonth, 1)}
              onMonthChange={(date) => {
                setCalendarMonth(date.getMonth());
                setCalendarYear(date.getFullYear());
              }}
              startMonth={startMonth}
              endMonth={endMonth}
              initialFocus
            />
            <div className="p-3 border-t text-xs text-muted-foreground">
              <div className="flex items-center gap-2">
                <span className="w-3 h-3 rounded bg-red-50"></span>
                <span>Festivo</span>
                <span className="w-3 h-3 rounded bg-gray-100 ml-2"></span>
                <span>Fin de semana</span>
              </div>
            </div>
          </PopoverContent>
        </Popover>

        {/* Botón para limpiar fecha */}
        {value && (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={clearDate}
            disabled={disabled}
            className="shrink-0"
          >
            <X className="h-4 w-4" />
          </Button>
        )}
      </div>

      {/* Input manual para fecha */}
      <Input
        id="fecha-picker"
        type="text"
        value={inputValue}
        onChange={handleInputChange}
        placeholder={placeholder}
        disabled={disabled}
        className="font-mono"
        maxLength={10}
      />

      {/* Indicador de estado */}
      {value && validacionData && (
        <div className={cn(
          'flex items-center gap-2 text-sm',
          validacionData.es_dia_habil ? 'text-green-600' : 'text-amber-600'
        )}>
          {validacionData.es_dia_habil ? (
            <>
              <CheckCircle2 className="h-4 w-4" />
              <span>Día hábil ({validacionData.dia_semana})</span>
            </>
          ) : (
            <>
              <AlertCircle className="h-4 w-4" />
              <span>
                {validacionData.es_festivo
                  ? `Festivo: ${validacionData.nombre_festivo}`
                  : 'Fin de semana'
                }
                {validacionData.fecha_sugerida && (
                  <Button
                    type="button"
                    variant="link"
                    className="h-auto p-0 ml-1"
                    onClick={() => {
                      setInputValue(format(validacionData.fecha_sugerida!, 'dd/MM/yyyy'));
                      onChange(validacionData.fecha_sugerida!);
                    }}
                  >
                    Usar {validacionData.fecha_sugerida}
                  </Button>
                )}
              </span>
            </>
          )}
        </div>
      )}

      {error && (
        <p className="text-sm text-destructive">{error}</p>
      )}
    </div>
  );
}

export default FechaHabilPicker;
