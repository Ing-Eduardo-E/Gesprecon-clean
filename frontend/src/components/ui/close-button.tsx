/**
 * INSTRUCCIÓN: BOTÓN DE CERRAR PARA FORMULARIOS
 * 
 * Este componente debe ser utilizado en TODOS los formularios del sistema.
 * Se ubica en la esquina superior derecha y redirige al dashboard al cerrar.
 * 
 * Características:
 * - Posición fija en esquina superior derecha
 * - Alto contraste para visibilidad
 * - Navegación automática al dashboard
 * - Accesible y responsive
 */

import * as React from "react"
import { X } from "lucide-react"
import { useNavigate } from "react-router-dom"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

interface CloseButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  redirectTo?: string // Ruta de redirección personalizada (por defecto: /dashboard)
  variant?: 'default' | 'subtle' | 'danger'
  size?: 'sm' | 'md' | 'lg'
  position?: 'absolute' | 'relative' // Posición del botón
  className?: string
}

const CloseButton = React.forwardRef<HTMLButtonElement, CloseButtonProps>(
  ({ 
    redirectTo = '/dashboard', 
    variant = 'default',
    size = 'md',
    position = 'absolute',
    className,
    onClick,
    ...props 
  }, ref) => {
    const navigate = useNavigate()

    const handleClose = (event: React.MouseEvent<HTMLButtonElement>) => {
      // Si se proporciona un onClick personalizado, ejecutarlo primero
      if (onClick) {
        onClick(event)
      }
      
      // Luego redirigir al dashboard
      navigate(redirectTo)
    }

    const sizeStyles = {
      sm: "h-8 w-8 text-xs",
      md: "h-9 w-9 text-sm", 
      lg: "h-10 w-10 text-base"
    }

    const variantStyles = {
      default: "bg-gesprecon-dark hover:bg-gesprecon-dark/90 text-gesprecon-warning hover:text-gesprecon-warning/90 border border-gesprecon-dark shadow-lg font-bold",
      subtle: "bg-transparent hover:bg-slate-100 text-slate-500 hover:text-slate-700",
      danger: "bg-red-100 hover:bg-red-200 text-red-600 hover:text-red-800 border border-red-300"
    }

    const positionStyles = {
      absolute: "absolute top-4 right-4 z-50",
      relative: "relative"
    }

    return (
      <Button
        ref={ref}
        variant="ghost"
        onClick={handleClose}
        className={cn(
          "rounded-full transition-all duration-200 shadow-sm hover:shadow-md",
          "focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500",
          "print:hidden", // Ocultar en impresión
          sizeStyles[size],
          variantStyles[variant],
          positionStyles[position],
          className
        )}
        title="Cerrar y volver al dashboard" // Tooltip accesible
        aria-label="Cerrar formulario"
        {...props}
      >
        <X className="h-5 w-5 font-bold stroke-[2.5]" />
      </Button>
    )
  }
)

CloseButton.displayName = "CloseButton"

export { CloseButton }
export type { CloseButtonProps }
