/**
 * Modal base para el módulo de contabilidad
 */

import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ContabilidadModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description?: string
  children: React.ReactNode
  footer?: React.ReactNode
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full'
  showCloseButton?: boolean
  closeOnOverlayClick?: boolean
  className?: string
  headerClassName?: string
  contentClassName?: string
  footerClassName?: string
  status?: {
    type: 'info' | 'warning' | 'error' | 'success'
    message: string
  }
}

const ContabilidadModal: React.FC<ContabilidadModalProps> = ({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
  size = 'md',
  showCloseButton = true,
  closeOnOverlayClick = true,
  className,
  headerClassName,
  contentClassName,
  footerClassName,
  status
}) => {
  const getSizeClasses = () => {
    switch (size) {
      case 'sm':
        return 'max-w-md'
      case 'md':
        return 'max-w-lg'
      case 'lg':
        return 'max-w-2xl'
      case 'xl':
        return 'max-w-4xl'
      case 'full':
        return 'max-w-full mx-4'
      default:
        return 'max-w-lg'
    }
  }

  const getStatusVariant = () => {
    switch (status?.type) {
      case 'info':
        return 'default'
      case 'warning':
        return 'secondary'
      case 'error':
        return 'destructive'
      case 'success':
        return 'default'
      default:
        return 'default'
    }
  }

  const getStatusColor = () => {
    switch (status?.type) {
      case 'info':
        return 'bg-blue-50 text-blue-800 border-blue-200'
      case 'warning':
        return 'bg-yellow-50 text-yellow-800 border-yellow-200'
      case 'error':
        return 'bg-red-50 text-red-800 border-red-200'
      case 'success':
        return 'bg-green-50 text-green-800 border-green-200'
      default:
        return 'bg-gray-50 text-gray-800 border-gray-200'
    }
  }

  return (
    <Dialog 
      open={open} 
      onOpenChange={onOpenChange}
    >
      <DialogContent 
        className={cn(
          getSizeClasses(),
          'p-0',
          className
        )}
        onPointerDownOutside={(e) => {
          if (!closeOnOverlayClick) {
            e.preventDefault()
          }
        }}
        onInteractOutside={(e) => {
          if (!closeOnOverlayClick) {
            e.preventDefault()
          }
        }}
      >
        {/* Header */}
        <DialogHeader className={cn(
          'px-6 py-4 border-b border-gray-200',
          headerClassName
        )}>
          <div className="flex items-center justify-between">
            <div className="flex-1">
              <DialogTitle className="text-lg font-semibold text-gray-900">
                {title}
              </DialogTitle>
              {description && (
                <DialogDescription className="mt-1 text-sm text-gray-600">
                  {description}
                </DialogDescription>
              )}
            </div>
            
            {showCloseButton && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onOpenChange(false)}
                className="h-8 w-8 p-0"
              >
                <X className="h-4 w-4" />
              </Button>
            )}
          </div>
          
          {/* Status Badge */}
          {status && (
            <div className={cn(
              'mt-3 p-3 rounded-md border',
              getStatusColor()
            )}>
              <div className="flex items-center space-x-2">
                <Badge variant={getStatusVariant()} className="text-xs">
                  {status.type.toUpperCase()}
                </Badge>
                <span className="text-sm font-medium">
                  {status.message}
                </span>
              </div>
            </div>
          )}
        </DialogHeader>

        {/* Content */}
        <div className={cn(
          'px-6 py-4',
          contentClassName
        )}>
          {children}
        </div>

        {/* Footer */}
        {footer && (
          <DialogFooter className={cn(
            'px-6 py-4 border-t border-gray-200',
            footerClassName
          )}>
            {footer}
          </DialogFooter>
        )}
      </DialogContent>
    </Dialog>
  )
}

// Componentes de utilidad para modales específicos
export const ConfirmModal: React.FC<
  Omit<ContabilidadModalProps, 'children' | 'footer'> & {
    message: string
    confirmText?: string
    cancelText?: string
    onConfirm: () => void
    onCancel?: () => void
    variant?: 'default' | 'destructive'
  }
> = ({
  message,
  confirmText = 'Confirmar',
  cancelText = 'Cancelar',
  onConfirm,
  onCancel,
  variant = 'default',
  ...modalProps
}) => {
  const handleConfirm = () => {
    onConfirm()
    modalProps.onOpenChange(false)
  }

  const handleCancel = () => {
    onCancel?.()
    modalProps.onOpenChange(false)
  }

  return (
    <ContabilidadModal
      {...modalProps}
      footer={
        <div className="flex justify-end space-x-2">
          <Button variant="outline" onClick={handleCancel}>
            {cancelText}
          </Button>
          <Button 
            variant={variant === 'destructive' ? 'destructive' : 'default'}
            onClick={handleConfirm}
          >
            {confirmText}
          </Button>
        </div>
      }
    >
      <p className="text-gray-700">{message}</p>
    </ContabilidadModal>
  )
}

export const InfoModal: React.FC<
  Omit<ContabilidadModalProps, 'children' | 'footer'> & {
    message: string
    buttonText?: string
    onButtonClick?: () => void
  }
> = ({
  message,
  buttonText = 'Entendido',
  onButtonClick,
  ...modalProps
}) => {
  const handleButtonClick = () => {
    onButtonClick?.()
    modalProps.onOpenChange(false)
  }

  return (
    <ContabilidadModal
      {...modalProps}
      footer={
        <div className="flex justify-end">
          <Button onClick={handleButtonClick}>
            {buttonText}
          </Button>
        </div>
      }
    >
      <p className="text-gray-700">{message}</p>
    </ContabilidadModal>
  )
}

export default ContabilidadModal