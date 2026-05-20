import React from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'
import { Save, X, Plus } from 'lucide-react'

interface FormFieldProps {
  label: string
  required?: boolean
  error?: string
  className?: string
  children: React.ReactNode
}

export const FormField: React.FC<FormFieldProps> = ({ 
  label, 
  required, 
  error, 
  className,
  children 
}) => {
  return (
    <div className={cn("space-y-2", className)}>
      <Label className="text-sm font-medium text-gray-700">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </Label>
      {children}
      {error && (
        <p className="text-sm text-red-600">{error}</p>
      )}
    </div>
  )
}

interface FormGridProps {
  children: React.ReactNode
  cols?: 1 | 2 | 3 | 4
  className?: string
}

export const FormGrid: React.FC<FormGridProps> = ({ children, cols = 2, className }) => {
  const gridCols = {
    1: "grid-cols-1",
    2: "grid-cols-1 md:grid-cols-2",
    3: "grid-cols-1 md:grid-cols-2 lg:grid-cols-3",
    4: "grid-cols-1 md:grid-cols-2 lg:grid-cols-4"
  }

  return (
    <div className={cn("grid gap-4 md:gap-6", gridCols[cols], className)}>
      {children}
    </div>
  )
}

interface FormCardProps {
  title: string
  description?: string
  children: React.ReactNode
  actions?: React.ReactNode
  className?: string
}

export const FormCard: React.FC<FormCardProps> = ({ 
  title, 
  description, 
  children, 
  actions,
  className 
}) => {
  return (
    <Card className={cn("w-full", className)}>
      <CardHeader>
        <CardTitle className="text-lg font-semibold">{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>
        {children}
        {actions && (
          <div className="flex flex-col sm:flex-row gap-2 sm:gap-4 mt-6 pt-4 border-t">
            {actions}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

interface FormActionsProps {
  onSave?: () => void
  onCancel?: () => void
  onAdd?: () => void
  saveLabel?: string
  cancelLabel?: string
  addLabel?: string
  isLoading?: boolean
  className?: string
}

export const FormActions: React.FC<FormActionsProps> = ({
  onSave,
  onCancel,
  onAdd,
  saveLabel = "Guardar",
  cancelLabel = "Cancelar",
  addLabel = "Agregar",
  isLoading,
  className
}) => {
  return (
    <div className={cn("flex flex-col sm:flex-row gap-2 sm:gap-4", className)}>
      {onSave && (
        <Button 
          onClick={onSave}
          disabled={isLoading}
          className="flex-1 sm:flex-none"
        >
          <Save className="mr-2 h-4 w-4" />
          {saveLabel}
        </Button>
      )}
      {onAdd && (
        <Button 
          onClick={onAdd}
          variant="outline"
          disabled={isLoading}
          className="flex-1 sm:flex-none"
        >
          <Plus className="mr-2 h-4 w-4" />
          {addLabel}
        </Button>
      )}
      {onCancel && (
        <Button 
          onClick={onCancel}
          variant="outline"
          disabled={isLoading}
          className="flex-1 sm:flex-none"
        >
          <X className="mr-2 h-4 w-4" />
          {cancelLabel}
        </Button>
      )}
    </div>
  )
}

// Componentes específicos para campos comunes
interface CurrencyInputProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  disabled?: boolean
}

export const CurrencyInput: React.FC<CurrencyInputProps> = ({ 
  value, 
  onChange, 
  placeholder = "0", 
  disabled 
}) => {
  const formatCurrency = (value: string) => {
    const numericValue = value.replace(/[^\d]/g, '')
    return numericValue.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const formatted = formatCurrency(e.target.value)
    onChange(formatted)
  }

  return (
    <div className="relative">
      <span className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500">
        $
      </span>
      <Input
        value={value}
        onChange={handleChange}
        placeholder={placeholder}
        disabled={disabled}
        className="pl-8"
      />
    </div>
  )
}

interface DocumentInputProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  disabled?: boolean
}

export const DocumentInput: React.FC<DocumentInputProps> = ({ 
  value, 
  onChange, 
  placeholder = "Número de documento", 
  disabled 
}) => {
  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const numericValue = e.target.value.replace(/[^\d]/g, '')
    onChange(numericValue)
  }

  return (
    <Input
      value={value}
      onChange={handleChange}
      placeholder={placeholder}
      disabled={disabled}
      maxLength={15}
    />
  )
}
