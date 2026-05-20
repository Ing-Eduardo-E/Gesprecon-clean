/**
 * Componente de paginación para catálogos presupuestales
 * Controles de navegación entre páginas con información detallada
 */

import { Button } from '@/components/ui/button'
import { 
  Select, 
  SelectContent, 
  SelectItem, 
  SelectTrigger, 
  SelectValue 
} from '@/components/ui/select'
import { 
  ChevronLeft, 
  ChevronRight, 
  ChevronsLeft, 
  ChevronsRight,
  Info
} from 'lucide-react'

interface PaginacionCatalogosProps {
  paginaActual: number
  totalPaginas: number
  totalRegistros: number
  registrosPorPagina: number
  onCambiarPagina: (pagina: number) => void
  className?: string
}

export function PaginacionCatalogos({
  paginaActual,
  totalPaginas,
  totalRegistros,
  registrosPorPagina,
  onCambiarPagina,
  className = ''
}: PaginacionCatalogosProps) {
  
  // Calcular rango de registros mostrados
  const registroInicio = (paginaActual - 1) * registrosPorPagina + 1
  const registroFin = Math.min(paginaActual * registrosPorPagina, totalRegistros)
  
  // No mostrar paginación si hay una sola página o menos
  if (totalPaginas <= 1) {
    return null
  }
  
  return (
    <div className={`flex items-center justify-between gap-4 px-4 py-3 border-t bg-muted/20 ${className}`}>
      {/* Información de registros */}
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Info className="w-4 h-4" />
        <span>
          {registroInicio} - {registroFin} de {totalRegistros}
        </span>
      </div>
      
      {/* Controles de paginación centrales */}
      <div className="flex items-center gap-1">
        {/* Ir a primera página */}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onCambiarPagina(1)}
          disabled={paginaActual === 1}
          className="h-8 w-8 p-0 hover:bg-primary/10"
          title="Primera página"
        >
          <ChevronsLeft className="w-4 h-4" />
        </Button>
        
        {/* Página anterior */}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onCambiarPagina(paginaActual - 1)}
          disabled={paginaActual === 1}
          className="h-8 w-8 p-0 hover:bg-primary/10"
          title="Página anterior"
        >
          <ChevronLeft className="w-4 h-4" />
        </Button>
        
        {/* Selector compacto de página con números visibles */}
        <div className="flex items-center gap-1 mx-2">
          {totalPaginas <= 7 ? (
            // Si hay pocas páginas, mostrar todas
            Array.from({ length: totalPaginas }, (_, i) => i + 1).map(pagina => (
              <Button
                key={pagina}
                variant={paginaActual === pagina ? "default" : "ghost"}
                size="sm"
                onClick={() => onCambiarPagina(pagina)}
                className="h-8 w-8 p-0 text-xs"
              >
                {pagina}
              </Button>
            ))
          ) : (
            // Para muchas páginas, mostrar selector compacto
            <>
              <Select
                value={paginaActual.toString()}
                onValueChange={(value) => onCambiarPagina(parseInt(value))}
              >
                <SelectTrigger className="w-16 h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {Array.from({ length: totalPaginas }, (_, i) => i + 1).map(pagina => (
                    <SelectItem key={pagina} value={pagina.toString()}>
                      {pagina}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <span className="text-xs text-muted-foreground px-1">de {totalPaginas}</span>
            </>
          )}
        </div>
        
        {/* Página siguiente */}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onCambiarPagina(paginaActual + 1)}
          disabled={paginaActual === totalPaginas}
          className="h-8 w-8 p-0 hover:bg-primary/10"
          title="Página siguiente"
        >
          <ChevronRight className="w-4 h-4" />
        </Button>
        
        {/* Ir a última página */}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onCambiarPagina(totalPaginas)}
          disabled={paginaActual === totalPaginas}
          className="h-8 w-8 p-0 hover:bg-primary/10"
          title="Última página"
        >
          <ChevronsRight className="w-4 h-4" />
        </Button>
      </div>
      
      {/* Información de página actual - compacta */}
      <div className="text-sm text-muted-foreground">
        Página {paginaActual} de {totalPaginas}
      </div>
    </div>
  )
}
