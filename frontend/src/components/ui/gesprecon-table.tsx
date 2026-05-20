/**
 * gesprecon-table.tsx
 * Sistema GESPRECON - Componentes de Tabla Estilizados
 *
 * Componentes de tabla con estilos predefinidos del sistema GESPRECON.
 * Estos componentes aplican automáticamente los colores y estilos corporativos.
 *
 * USO:
 * ```tsx
 * import {
 *   GespreconTable,
 *   GespreconTableHeader,
 *   GespreconTableHead,
 *   GespreconTableBody,
 *   GespreconTableRow,
 *   GespreconTableCell
 * } from '@/components/ui/gesprecon-table'
 *
 * <GespreconTable>
 *   <GespreconTableHeader>
 *     <GespreconTableRow>
 *       <GespreconTableHead>Nombre</GespreconTableHead>
 *     </GespreconTableRow>
 *   </GespreconTableHeader>
 *   <GespreconTableBody>
 *     <GespreconTableRow>
 *       <GespreconTableCell>Valor</GespreconTableCell>
 *     </GespreconTableRow>
 *   </GespreconTableBody>
 * </GespreconTable>
 * ```
 *
 * COLORES DEL SISTEMA:
 * - Header Background: #15803d (gesprecon-success-700) - Verde corporativo
 * - Header Text: #cbd5e1 (gesprecon-neutral-300) - Gris claro
 * - Row Hover: #f8fafc (gesprecon-neutral-50) - Gris muy claro
 */

import * as React from "react"
import { cn } from "@/lib/theme"
import {
  Table,
  TableHeader,
  TableBody,
  TableFooter,
  TableRow,
  TableHead,
  TableCell,
  TableCaption
} from "@/components/ui/table"

// ============================================================================
// GESPRECON TABLE - Contenedor con estilos corporativos
// ============================================================================

interface GespreconTableProps extends React.HTMLAttributes<HTMLTableElement> {
  /**
   * Habilitar contenedor con borde y sombra
   * @default true
   */
  withContainer?: boolean
}

export const GespreconTable = React.forwardRef<
  HTMLTableElement,
  GespreconTableProps
>(({ className, withContainer = true, children, ...props }, ref) => {
  if (withContainer) {
    return (
      <div className="overflow-hidden rounded-lg border border-border bg-card">
        <Table ref={ref} className={className} {...props}>
          {children}
        </Table>
      </div>
    )
  }

  return (
    <Table ref={ref} className={className} {...props}>
      {children}
    </Table>
  )
})
GespreconTable.displayName = "GespreconTable"

// ============================================================================
// GESPRECON TABLE HEADER - Header con fondo verde corporativo
// ============================================================================

export const GespreconTableHeader = React.forwardRef<
  HTMLTableSectionElement,
  React.HTMLAttributes<HTMLTableSectionElement>
>(({ className, style, ...props }, ref) => (
  <TableHeader
    ref={ref}
    className={cn("border-b border-border bg-gesprecon-success-700", className)}
    style={{ backgroundColor: "#15803d", ...style }}
    {...props}
  />
))
GespreconTableHeader.displayName = "GespreconTableHeader"

// ============================================================================
// GESPRECON TABLE HEAD - Celda de header con texto claro centrado
// ============================================================================

interface GespreconTableHeadProps extends React.ThHTMLAttributes<HTMLTableCellElement> {
  /**
   * Alineación del texto
   * @default "center"
   */
  align?: "left" | "center" | "right"
}

export const GespreconTableHead = React.forwardRef<
  HTMLTableCellElement,
  GespreconTableHeadProps
>(({ className, style, align = "center", ...props }, ref) => {
  const alignClass = 
    align === "center" ? "!text-center" :
    align === "right" ? "!text-right" :
    "!text-left"

  return (
    <TableHead
      ref={ref}
      className={cn(
        "!text-gesprecon-neutral-300 font-medium text-sm",
        alignClass,
        className
      )}
      style={{ color: "#cbd5e1", textAlign: align, ...style }}
      {...props}
    />
  )
})
GespreconTableHead.displayName = "GespreconTableHead"

// ============================================================================
// GESPRECON TABLE BODY - Body con estilos de hover
// ============================================================================

export const GespreconTableBody = React.forwardRef<
  HTMLTableSectionElement,
  React.HTMLAttributes<HTMLTableSectionElement>
>(({ className, ...props }, ref) => (
  <TableBody ref={ref} className={className} {...props} />
))
GespreconTableBody.displayName = "GespreconTableBody"

// ============================================================================
// GESPRECON TABLE ROW - Fila con hover effect
// ============================================================================

interface GespreconTableRowProps extends React.HTMLAttributes<HTMLTableRowElement> {
  /**
   * Fila seleccionada
   */
  selected?: boolean
}

export const GespreconTableRow = React.forwardRef<
  HTMLTableRowElement,
  GespreconTableRowProps
>(({ className, selected, ...props }, ref) => (
  <TableRow
    ref={ref}
    className={cn(
      "border-b border-border hover:bg-gesprecon-neutral-50 transition-colors",
      selected && "bg-gesprecon-primary-50 hover:bg-gesprecon-primary-100",
      className
    )}
    {...props}
  />
))
GespreconTableRow.displayName = "GespreconTableRow"

// ============================================================================
// GESPRECON TABLE CELL - Celda de datos
// ============================================================================

interface GespreconTableCellProps extends React.TdHTMLAttributes<HTMLTableCellElement> {
  /**
   * Variante de estilo
   */
  variant?: "default" | "bold" | "muted" | "primary"
  /**
   * Alineación del texto
   */
  align?: "left" | "center" | "right"
}

export const GespreconTableCell = React.forwardRef<
  HTMLTableCellElement,
  GespreconTableCellProps
>(({ className, variant = "default", align = "left", ...props }, ref) => {
  const variantClass =
    variant === "bold" ? "font-semibold text-gesprecon-neutral-900" :
    variant === "muted" ? "text-sm text-gesprecon-neutral-600" :
    variant === "primary" ? "font-medium text-gesprecon-neutral-900" :
    "text-foreground text-sm"

  const alignClass =
    align === "center" ? "text-center" :
    align === "right" ? "text-right" :
    "text-left"

  return (
    <TableCell
      ref={ref}
      className={cn(variantClass, alignClass, "py-3", className)}
      {...props}
    />
  )
})
GespreconTableCell.displayName = "GespreconTableCell"

// ============================================================================
// GESPRECON TABLE FOOTER - Footer con estilos
// ============================================================================

export const GespreconTableFooter = React.forwardRef<
  HTMLTableSectionElement,
  React.HTMLAttributes<HTMLTableSectionElement>
>(({ className, ...props }, ref) => (
  <TableFooter ref={ref} className={className} {...props} />
))
GespreconTableFooter.displayName = "GespreconTableFooter"

// ============================================================================
// GESPRECON TABLE CAPTION - Caption con estilos
// ============================================================================

export const GespreconTableCaption = React.forwardRef<
  HTMLTableCaptionElement,
  React.HTMLAttributes<HTMLTableCaptionElement>
>(({ className, ...props }, ref) => (
  <TableCaption ref={ref} className={className} {...props} />
))
GespreconTableCaption.displayName = "GespreconTableCaption"

// ============================================================================
// EXPORTS
// ============================================================================

export {
  // También exportar los componentes base por si se necesitan
  Table,
  TableHeader,
  TableBody,
  TableFooter,
  TableRow,
  TableHead,
  TableCell,
  TableCaption
}
