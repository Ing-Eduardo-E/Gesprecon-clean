/**
 * Componente de tabla para mostrar catálogos presupuestales
 * Usa shadcn/ui Table con paleta de colores GESPRECON
 */

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { AlertCircle, FileText } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { TipoCuenta } from '../../../shared/types/presupuestal.types'
import type { CatalogoPresupuestal } from '../../../shared/types/presupuestal.types'
import { PaginacionCatalogos } from './PaginacionCatalogos'

interface TablaCatalogosProps {
  catalogos: CatalogoPresupuestal[]
  cargando: boolean
  error: string | null
  titulo: string
  descripcion?: string
  className?: string
  // Props de paginación
  paginaActual?: number
  totalPaginas?: number
  totalRegistros?: number
  registrosPorPagina?: number
  onCambiarPagina?: (pagina: number) => void
  mostrarPaginacion?: boolean
}

export function TablaCatalogos({
  catalogos,
  cargando,
  error,
  titulo,
  descripcion,
  className = '',
  // Props de paginación
  paginaActual = 1,
  totalPaginas = 1,
  totalRegistros = 0,
  registrosPorPagina = 25,
  onCambiarPagina,
  mostrarPaginacion = false
}: TablaCatalogosProps) {
  
  /**
   * Obtiene el color del badge según el tipo de cuenta
   */
  const obtenerColorTipo = (tipo: TipoCuenta) => {
    return tipo === TipoCuenta.AUXILIAR 
      ? 'bg-primary/10 text-primary border-primary/20' 
      : 'bg-secondary/10 text-secondary border-secondary/20'
  }

  /**
   * Obtiene el texto descriptivo del nivel
   */
  const obtenerDescripcionNivel = (nivel: number) => {
    const descripciones = {
      1: 'Principal',
      2: 'Grupo',
      3: 'Subgrupo',
      4: 'Cuenta',
      5: 'Subcuenta',
      6: 'Auxiliar'
    }
    return descripciones[nivel as keyof typeof descripciones] || `Nivel ${nivel}`
  }

  /**
   * Obtiene el color del badge según el nivel
   */
  const obtenerColorNivel = (nivel: number) => {
    const colores = {
      1: 'bg-red-100 text-red-800 border-red-200',
      2: 'bg-orange-100 text-orange-800 border-orange-200',
      3: 'bg-yellow-100 text-yellow-800 border-yellow-200',
      4: 'bg-green-100 text-green-800 border-green-200',
      5: 'bg-blue-100 text-blue-800 border-blue-200',
      6: 'bg-purple-100 text-purple-800 border-purple-200'
    }
    return colores[nivel as keyof typeof colores] || 'bg-gray-100 text-gray-800 border-gray-200'
  }

  /**
   * Renderiza el skeleton de carga
   */
  const renderizarSkeletonCarga = () => (
    <div className="space-y-3">
      {Array.from({ length: 8 }).map((_, index) => (
        <div key={index} className="flex items-center space-x-4">
          <Skeleton className="h-4 w-20" />
          <Skeleton className="h-4 w-12" />
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-4 flex-1" />
          <Skeleton className="h-4 w-32" />
        </div>
      ))}
    </div>
  )

  return (
    <Card className={`w-full ${className}`}>
      <CardHeader className="bg-primary text-white">
        <CardTitle className="text-lg font-medium flex items-center gap-2">
          <FileText className="w-4 h-4" />
          {titulo}
        </CardTitle>
        {descripcion && (
          <p className="text-primary-foreground/80 text-sm mt-1">{descripcion}</p>
        )}
      </CardHeader>
      
      <CardContent className="p-6">
        {error && (
          <Alert className="mb-4" variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              {error}
            </AlertDescription>
          </Alert>
        )}

        {cargando ? (
          renderizarSkeletonCarga()
        ) : catalogos.length === 0 ? (
          <div className="text-center py-8">
            <FileText className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-muted-foreground">No hay catálogos disponibles para mostrar</p>
          </div>
        ) : (
          <TooltipProvider>
            <div className="overflow-x-auto">
              <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Código</TableHead>
                  <TableHead>Nivel</TableHead>
                  <TableHead>Tipo</TableHead>
                  <TableHead className="min-w-[300px]">Nombre de la Cuenta</TableHead>
                  <TableHead className="min-w-[400px]">Definición</TableHead>
                  <TableHead className="min-w-[200px]">Soporte Legal</TableHead>
                </TableRow>
              </TableHeader>
              
              <TableBody>
                {catalogos.map((catalogo) => (
                  <TableRow key={catalogo.id}>
                    <TableCell className="font-mono text-sm">
                      {catalogo.id}
                    </TableCell>
                    
                    <TableCell className="font-semibold text-primary">
                      {catalogo.codigo_completo}
                    </TableCell>
                    
                    <TableCell>
                      <Tooltip>
                        <TooltipTrigger>
                          <Badge 
                            variant="outline"
                            className={obtenerColorNivel(catalogo.nivel)}
                          >
                            {catalogo.nivel}
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>
                          <p>Nivel {catalogo.nivel}: {obtenerDescripcionNivel(catalogo.nivel)}</p>
                        </TooltipContent>
                      </Tooltip>
                    </TableCell>
                    
                    <TableCell>
                      <Tooltip>
                        <TooltipTrigger>
                          <Badge 
                            className={`flex items-center justify-center gap-1 ${obtenerColorTipo(catalogo.tipo)} font-semibold min-w-[32px]`}
                            variant="outline"
                          >
                            {catalogo.tipo}
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>
                          <p>{catalogo.tipo === TipoCuenta.AUXILIAR ? 'Auxiliar (A)' : 'Cuenta Final (C)'}</p>
                        </TooltipContent>
                      </Tooltip>
                    </TableCell>
                    
                    <TableCell className="font-medium">
                      {catalogo.nombre_cuenta}
                    </TableCell>
                    
                    <TableCell className="text-sm text-muted-foreground">
                      <div className="max-w-md">
                        {catalogo.definicion || 'Sin definición disponible'}
                      </div>
                    </TableCell>
                    
                    <TableCell className="text-sm text-muted-foreground">
                      <div className="max-w-sm">
                        {catalogo.soporte_legal || 'No especificado'}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            
            {/* Información de totales */}
            <div className="mt-4 flex justify-between items-center text-sm text-muted-foreground bg-muted px-4 py-2 rounded">
              <span>Total de registros: <strong>{catalogos.length}</strong></span>
              <span>
                Auxiliares: <strong>{catalogos.filter(c => c.tipo === TipoCuenta.AUXILIAR).length}</strong> | 
                Cuentas Finales: <strong>{catalogos.filter(c => c.tipo === TipoCuenta.CUENTA_FINAL).length}</strong>
              </span>
            </div>
            </div>
          </TooltipProvider>
        )}
      </CardContent>
      
      {/* Paginación */}
      {mostrarPaginacion && onCambiarPagina && catalogos.length > 0 && (
        <PaginacionCatalogos
          paginaActual={paginaActual}
          totalPaginas={totalPaginas}
          totalRegistros={totalRegistros}
          registrosPorPagina={registrosPorPagina}
          onCambiarPagina={onCambiarPagina}
        />
      )}
    </Card>
  )
}
